"""Phone notifications: what they say, when they go, and that none goes twice."""

from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from firebase_admin import exceptions, messaging
from firebase_admin._messaging_encoder import MessageEncoder
from httpx import AsyncClient

from app.models.profile import BirthDetails, CurrentLocation, NotificationPreferences
from app.models.push import PushBroadcast, PushDelivery, PushDevice, PushSettings
from app.schemas.astrology import KPCalculateRequest
from app.schemas.push import PushBroadcastInput, PushWords
from app.services.astrology.daily_horoscope import SIGN_NAMES_ORDERED
from app.services.astrology.dasha_calculator import calculate_advanced_dasha
from app.services.push import broadcast, devices, messages, schedule, sender, wording
from app.services.push.messages import KINDS, plan
from app.services.push.person import Person, person_of, zone_point

from .conftest import requires_mongo

ALL = frozenset(KINDS)
FCM = "fcm_test_token_" + "x" * 40


def someone(
    born: date | None = date(1991, 4, 12),
    at: str | None = "09:20",
    language: str = "en",
    **birth: Any,
) -> SimpleNamespace:
    details = BirthDetails(
        date_of_birth=born,
        time_of_birth=at,
        is_time_known=at is not None,
        latitude=22.57,
        longitude=88.36,
        timezone="Asia/Kolkata",
        **birth,
    )
    return SimpleNamespace(
        language=language,
        birth=details,
        current_location=CurrentLocation(),
        notifications=NotificationPreferences(),
    )


# -------------------------------------------------------------- the person
def test_sign_and_star_come_from_the_birth_moment() -> None:
    person = person_of(someone())
    assert (SIGN_NAMES_ORDERED[person.sign]["en"], person.star) == ("Aquarius", 24)


def test_without_a_time_the_sign_is_named_only_when_certain() -> None:
    assert person_of(someone(at=None)).sign is None  # the Moon changed sign that day
    certain = person_of(someone(born=date(1991, 4, 14), at=None))
    with_time = person_of(someone(born=date(1991, 4, 14), at="12:00"))
    assert certain.sign == with_time.sign is not None


@pytest.mark.parametrize("clock", ["", "25:00", "10:75", "noon", None])
def test_an_unreadable_time_is_an_unknown_time(clock: str | None) -> None:
    user = someone()
    user.birth = user.birth.model_copy(update={"time_of_birth": clock, "is_time_known": True})
    person = person_of(user)
    assert person.born_at is None and person.moon is None


def test_nobody_signed_in() -> None:
    person = person_of(None, language="bn", zone="Europe/London")
    assert (person.sign, person.language, person.zone) == (None, "bn", "Europe/London")


def test_birth_place_is_not_used_by_someone_living_elsewhere() -> None:
    assert person_of(someone(), zone="Asia/Kolkata").place == (22.6, 88.4)
    assert person_of(someone(), zone="Europe/London").place is None
    assert zone_point("Europe/London")[0] == pytest.approx(51.5, abs=0.2)
    assert zone_point("America/New_York")[1] == pytest.approx(-74, abs=0.2)


@pytest.mark.parametrize("name", [None, "", "Mars/Crater", "../etc/passwd", "Asia", "a" * 300])
def test_a_bad_time_zone_becomes_indias(name: str | None) -> None:
    assert devices.known_zone(name) == "Asia/Kolkata"


# ------------------------------------------------------------ the messages
def test_each_sign_gets_its_own_words() -> None:
    day = date(2027, 1, 2)
    for lang in ("en", "bn", "hi"):
        bodies, titles = set(), set()
        for sign in range(12):
            made = messages.daily(Person(language=lang, sign=sign), day)
            assert SIGN_NAMES_ORDERED[sign][lang] in made.title
            bodies.add(made.body)
            titles.add(made.title)
        assert len(bodies) == len(titles) == 12


def test_an_unknown_sign_is_never_named_and_asked_for_once_a_week() -> None:
    saturday = messages.daily(Person(signed_in=True), date(2027, 1, 2))
    monday = messages.daily(Person(signed_in=True), date(2027, 1, 4))
    assert "birth details" not in saturday.body and saturday.url == "/tools/horoscope"
    assert "birth details" in monday.body and monday.url == "/profile/birth-details"
    assert messages.daily(Person(), date(2027, 1, 4)).url == "/tools/horoscope"


def test_ekadashi_names_its_hours() -> None:
    made = messages.holy_day(person_of(someone()), date(2027, 1, 3))
    assert made is not None
    assert made.title == "Today is Saphala Ekadashi"
    assert "Tithi: 2 January, 2:25 PM to today, 4:09 PM" in made.body
    assert "Break the fast: 4 January, 6:18 AM to 8:27 AM" in made.body


def test_hours_that_depend_on_a_place_need_one() -> None:
    made = messages.holy_day(Person(), date(2027, 1, 3))
    assert made is not None and "Tithi" in made.body
    assert "Puja" not in made.body and "fast" not in made.body


def test_an_eclipse_that_cannot_be_seen_is_not_announced() -> None:
    for day in (date(2027, 2, 6), date(2027, 2, 7)):  # annular, over South America and Africa
        made = messages.holy_day(person_of(someone()), day)
        assert made is None or made.topic != "eclipse"


def test_monthly_vrats_only_when_asked_for() -> None:
    def count(every: bool) -> int:
        days = (date(2027, 1, 1) + timedelta(days=n) for n in range(60))
        return sum(messages.holy_day(Person(), day, every=every) is not None for day in days)

    assert count(False) < count(True)


def test_own_chart_differs_from_person_to_person() -> None:
    days = [date(2027, 1, 1) + timedelta(days=n) for n in range(60)]
    one, two = person_of(someone()), person_of(someone(born=date(1985, 11, 3), at="22:10"))
    first = [(d, m.title) for d in days if (m := messages.own_chart(one, d))]
    second = [(d, m.title) for d in days if (m := messages.own_chart(two, d))]
    assert first and second and first != second


def test_every_message_is_whole_in_every_language() -> None:
    """Three months: nothing left unfilled, nothing empty, small enough for Firebase."""
    forbidden = ("{", "}", "None", "death", "মৃত্যু", "मृत्यु", "divorce")
    for lang in ("en", "bn", "hi"):
        person = person_of(someone(language=lang))
        for n in range(90):
            for made in plan(person, date(2027, 1, 1) + timedelta(days=n), ALL, every_vrat=True):
                text = f"{made.title}\n{made.body}"
                assert made.title and made.body and made.url.startswith("/")
                assert not any(word in text for word in forbidden), text
                assert len(text.encode()) < 3000
                if lang != "bn":
                    assert not any("০" <= c <= "৯" for c in text)
                if lang != "hi":
                    assert not any("ऄ" <= c <= "ह" for c in text), text


def test_the_limit_keeps_the_most_important() -> None:
    day = date(2027, 1, 15)
    everything = plan(person_of(someone()), day, ALL)
    assert [m.kind for m in plan(person_of(someone()), day, ALL, limit=1)] == ["daily"]
    assert plan(person_of(someone()), day, ALL, limit=2) == everything[:2]


def test_clock_words() -> None:
    at = datetime(2027, 1, 2, 18, 5)
    assert wording.clock(at, "bn") == "সন্ধ্যা ৬:০৫"
    assert wording.clock(at, "hi") == "शाम 6:05"
    assert wording.clock(datetime(2027, 1, 2, 0, 5), "en") == "12:05 AM"


# ---------------------------------------------------------------- the time
def on(**changes: Any) -> Any:
    """Settings without a database behind them."""
    base = {name: field.default for name, field in PushSettings.model_fields.items()}
    return SimpleNamespace(**{**base, "daily_enabled": True, **changes})


@pytest.mark.parametrize(
    ("zone", "utc", "due"),
    [
        ("Asia/Kolkata", (2, 59), False),
        ("Asia/Kolkata", (3, 0), True),  # 8:30 in India
        ("Asia/Kolkata", (5, 59), True),
        ("Asia/Kolkata", (6, 0), False),  # too late for a good morning
        ("Europe/London", (3, 0), False),
        ("Europe/London", (8, 30), True),
    ],
)
def test_each_phone_by_its_own_clock(zone: str, utc: tuple[int, int], due: bool) -> None:
    now = datetime(2027, 1, 2, *utc, tzinfo=UTC)
    assert bool(schedule.due_kinds(on(), zone, now)) is due


def test_switching_on_late_waits_for_tomorrow() -> None:
    now = datetime(2027, 1, 2, 4, 0, tzinfo=UTC)
    assert not schedule.due_kinds(on(daily_changed_at=now), "Asia/Kolkata", now)
    tomorrow = now + timedelta(days=1)
    assert schedule.due_kinds(on(daily_changed_at=now), "Asia/Kolkata", tomorrow)


def test_everything_starts_switched_off() -> None:
    assert not schedule.enabled_kinds(on(daily_enabled=False))


def test_the_persons_own_switches() -> None:
    user = someone()
    assert schedule.wanted_kinds(user, ALL) == ALL
    user.notifications = NotificationPreferences(daily_horoscope=False)
    assert schedule.wanted_kinds(user, ALL) == {"tithi", "chart"}
    user.notifications = NotificationPreferences(remedy_reminders=False)
    assert schedule.wanted_kinds(user, ALL) == {"daily"}
    user.notifications = NotificationPreferences(push=False)
    assert not schedule.wanted_kinds(user, ALL)


# ------------------------------------------------------------- the sending
@pytest.mark.parametrize(
    ("error", "outcome"),
    [
        (None, "sent"),
        (messaging.UnregisteredError("gone"), "dead"),
        (messaging.SenderIdMismatchError("other project"), "dead"),
        (exceptions.InvalidArgumentError("The registration token is not a valid one"), "dead"),
        (exceptions.InvalidArgumentError("Message too big"), "failed"),
        (exceptions.UnavailableError("busy"), "retry"),
        (messaging.QuotaExceededError("slow down"), "retry"),
        (messaging.ThirdPartyAuthError("no key"), "failed"),
        (RuntimeError("?"), "failed"),
    ],
)
def test_reading_firebases_answer(error: Exception | None, outcome: str) -> None:
    assert sender._read(error).outcome == outcome


async def test_a_broken_batch_does_not_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*_: Any, **__: Any) -> None:
        raise exceptions.UnavailableError("no network")

    monkeypatch.setattr(messaging, "send_each", broken)
    monkeypatch.setattr(sender.firebase, "get_app", lambda: None)
    made = messages.daily(Person(sign=1), date(2027, 1, 2))
    results = await sender.send([(FCM, made)] * 60)
    assert [r.outcome for r in results] == ["retry"] * 60


# ---------------------------------------------------------- with a database
@pytest.fixture
async def outbox(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[list[Any]]:
    """Catches what would go to Firebase. `answers` decides how each one went."""
    sent: list[Any] = []

    async def catch(items: list[tuple[str, messages.Message]]) -> list[sender.Result]:
        sent.extend(items)
        return [answers.get(token, sender.Result("sent")) for token, _ in items]

    answers: dict[str, sender.Result] = {}
    monkeypatch.setattr(sender, "send", catch)
    monkeypatch.setattr(sender, "is_ready", lambda: True)
    monkeypatch.setattr(schedule, "_done", set())
    client.answers = answers  # type: ignore[attr-defined]
    yield sent


NOW = datetime(2027, 1, 2, 3, 5, tzinfo=UTC)


async def switch_on(**changes: Any) -> None:
    doc = await schedule.change_settings({"daily_enabled": True, **changes}, admin_id=None)
    doc.daily_changed_at = doc.tithi_changed_at = doc.chart_changed_at = NOW - timedelta(days=3)
    await doc.save()


@requires_mongo
async def test_a_restart_never_sends_twice(client: AsyncClient, outbox: list[Any]) -> None:
    await devices.register(FCM, user_id=None, platform="android", language="bn")
    await schedule.tick(NOW)
    assert not outbox  # nothing is switched on yet
    await switch_on()
    await schedule.tick(NOW)
    schedule._done.clear()  # what a restart forgets
    await schedule.tick(NOW + timedelta(minutes=1))
    assert len(outbox) == 1 and outbox[0][1].title == "আজকের রাশিফল দেখে নিন"
    await schedule.tick(NOW + timedelta(days=1))
    assert len(outbox) == 2


@requires_mongo
async def test_a_busy_firebase_is_tried_three_times(client: AsyncClient, outbox: list[Any]) -> None:
    await devices.register(FCM, user_id=None, platform="android")
    await switch_on()
    client.answers[FCM] = sender.Result("retry", "busy")  # type: ignore[attr-defined]
    for minute in range(6):
        await schedule.tick(NOW + timedelta(minutes=minute))
    assert len(outbox) == 3
    row = await PushDelivery.find_one()
    assert row is not None and (row.status, row.attempts) == ("failed", 3)


@requires_mongo
async def test_a_phone_without_the_app_is_forgotten(client: AsyncClient, outbox: list[Any]) -> None:
    await devices.register(FCM, user_id=None, platform="android")
    await switch_on()
    client.answers[FCM] = sender.Result("dead", "gone")  # type: ignore[attr-defined]
    await schedule.tick(NOW)
    assert await PushDevice.find_all().count() == 0


@requires_mongo
async def test_iphones_wait(client: AsyncClient, outbox: list[Any]) -> None:
    await devices.register("a1" * 32, user_id=None, platform="ios")
    await switch_on()
    await schedule.tick(NOW)
    assert not outbox and await PushDevice.find_all().count() == 1


@requires_mongo
async def test_a_phone_changes_hands(client: AsyncClient, outbox: list[Any]) -> None:
    from .test_profile import signed_in

    auth = await signed_in(client, email="push_owner@test.dev")
    body = {"token": FCM, "platform": "android", "language": "hi", "timezone": "Asia/Dhaka"}
    assert (await client.post("/api/v1/push/devices", headers=auth, json=body)).status_code == 200
    phone = await PushDevice.find_one()
    assert phone is not None and phone.user_id is not None
    assert (phone.language, phone.timezone) == ("hi", "Asia/Dhaka")

    # An older build of the App says less, and must not wipe what is known.
    old = {"token": FCM, "platform": "android"}
    await client.post("/api/v1/users/me/device-token", headers=auth, json=old)
    phone = await PushDevice.find_one()
    assert phone is not None and phone.language == "hi"

    assert (await client.post("/api/v1/push/devices", json=body)).status_code == 200
    phone = await PushDevice.find_one()
    assert phone is not None and phone.user_id is None
    assert await PushDevice.find_all().count() == 1


@requires_mongo
async def test_old_tokens_move_once(client: AsyncClient, outbox: list[Any]) -> None:
    from app.models.user import User

    from .test_profile import signed_in

    await signed_in(client, email="push_old@test.dev")
    users = User.get_pymongo_collection()
    await users.update_one({"email": "push_old@test.dev"}, {"$set": {"device_tokens": [FCM, ""]}})
    assert await devices.adopt_old_tokens() == 1
    await devices.register(FCM, user_id=None, platform="android")
    assert await devices.adopt_old_tokens() == 0
    phone = await PushDevice.find_one()
    assert phone is not None and phone.user_id is None


@requires_mongo
async def test_bad_phones_and_strangers_are_refused(client: AsyncClient) -> None:
    for token in ("short", "x" * 501, "has a space in it, which no token does"):
        body = {"token": token, "platform": "android"}
        assert (await client.post("/api/v1/push/devices", json=body)).status_code == 422
    assert (await client.get("/api/v1/admin/push")).status_code == 401
    assert (await client.post("/api/v1/admin/push/test", json={})).status_code == 401


@pytest.mark.parametrize(
    ("born", "clock"),
    [
        (date(1982, 2, 1), "12:01"),  # changes 24 minutes after midnight: rounding decides the day
        (date(1974, 8, 2), "09:30"),
        (date(2001, 6, 15), "23:40"),
    ],
)
def test_a_dasha_is_announced_on_the_day_the_dasha_page_gives(born: date, clock: str) -> None:
    hour, minute = map(int, clock.split(":"))
    place = {"latitude": 22.57, "longitude": 88.36}
    page = calculate_advanced_dasha(
        KPCalculateRequest(
            name="Test",
            day=born.day,
            month=born.month,
            year=born.year,
            hour=hour,
            minute=minute,
            period="24H",
            timezone_name="Asia/Kolkata",
            timezone=5.5,
            ayanamsa="lahiri",
            target_date="2027-03-01",
            **place,
        )
    ).current_running_dasha
    ends = datetime.fromisoformat(page.pd_end_at).astimezone(ZoneInfo("Asia/Kolkata")).date()
    user = SimpleNamespace(
        language="en",
        current_location=CurrentLocation(),
        birth=BirthDetails(
            date_of_birth=born,
            time_of_birth=clock,
            is_time_known=True,
            timezone="Asia/Kolkata",
            **place,
        ),
    )
    person = person_of(user)
    said = [
        messages._dasha_change(person, ends + timedelta(days=d)) is not None for d in (-1, 0, 1)
    ]
    assert said == [False, True, False]


# ------------------------------------------------ messages an admin writes
BN = {"title": "নতুন বছরের শুভেচ্ছা", "body": "আজ সব রিপোর্টে ছাড়।"}
EN = {"title": "Happy new year", "body": "All reports are on offer today."}


def test_a_language_left_empty_gets_another() -> None:
    both = {"en": EN, "bn": BN}
    assert broadcast.words_for(both, "bn") == BN
    assert broadcast.words_for(both, "hi") == broadcast.words_for(both, None) == EN
    assert broadcast.words_for({"bn": BN}, "en") == BN


def test_written_words_are_tidied_and_checked() -> None:
    words = PushWords(title="  Happy \n new  year ", body=" One \r\n\n\n\n two  words \n")
    assert (words.title, words.body) == ("Happy new year", "One\n\ntwo words")
    for title, body in (("", "x"), ("  ", "x"), ("x", " \n "), ("x" * 81, "x"), ("x", "x" * 501)):
        with pytest.raises(ValueError):
            PushWords(title=title, body=body)
    with pytest.raises(ValueError):
        PushBroadcastInput(request_id=uuid4(), text={})
    with pytest.raises(ValueError):
        PushBroadcastInput(request_id=uuid4(), text={"en": EN}, page="https://example.com")


def test_the_longest_message_fits_in_firebases_limit() -> None:
    text = {"bn": {"title": "ক্ষ" * 26, "body": "ক্ষ" * 166}}
    made = sender._build(FCM, broadcast.message_for(text, "ai_astrologer", "a" * 24, "bn"))
    # Firebase takes 4096 bytes; a Bengali letter is three.
    assert len(str(MessageEncoder().default(made)).encode()) < 4000
    assert made.data == {"url": "/ai-astrologer", "kind": "custom"}


def test_two_written_messages_do_not_replace_each_other() -> None:
    one, two = (
        sender._build(FCM, broadcast.message_for({"en": EN}, "app", topic, None)).android
        for topic in ("one", "two")
    )
    assert one.notification.tag != two.notification.tag
    assert one.collapse_key is None and one.notification.channel_id == "updates"
    # Firebase's own wording of it, or the phone stays quiet.
    made = MessageEncoder().default(
        sender._build(FCM, broadcast.message_for({"en": EN}, "app", "x", None))
    )
    heard = made["android"]["notification"]
    assert heard["sound"] == "notification"
    assert heard["notification_priority"] == "PRIORITY_HIGH"


def phone(name: str) -> str:
    return f"fcm_{name}_" + "x" * 40


async def write(**text: dict[str, str]) -> PushBroadcast:
    return await broadcast.create(
        PushBroadcastInput(request_id=uuid4(), text=text, page="reports"), admin_id=None
    )


@requires_mongo
async def test_everyone_gets_it_once_in_their_own_language(
    client: AsyncClient, outbox: list[Any]
) -> None:
    await devices.register(phone("bn"), user_id=None, platform="android", language="bn")
    await devices.register(phone("hi"), user_id=None, platform="android", language="hi")
    await devices.register("b2" * 32, user_id=None, platform="ios")
    doc = await write(en=EN, bn=BN)
    await schedule.tick()  # with every daily kind switched off
    await devices.register(phone("late"), user_id=None, platform="android")
    await schedule.tick()
    assert sorted((token, m.title) for token, m in outbox) == [
        (phone("bn"), BN["title"]),
        (phone("hi"), EN["title"]),
    ]
    doc = await PushBroadcast.get(doc.id)
    assert doc is not None and (doc.status, doc.sent, doc.failed) == ("done", 2, 0)


@requires_mongo
async def test_a_restart_halfway_carries_on(client: AsyncClient, outbox: list[Any]) -> None:
    await devices.register(phone("busy"), user_id=None, platform="android")
    await devices.register(phone("fine"), user_id=None, platform="android")
    await devices.register(phone("gone"), user_id=None, platform="android")
    client.answers[phone("busy")] = sender.Result("retry", "busy")  # type: ignore[attr-defined]
    client.answers[phone("gone")] = sender.Result("dead", "gone")  # type: ignore[attr-defined]
    doc = await write(en=EN)
    await schedule.tick()
    found = await PushBroadcast.get(doc.id)
    assert found is not None and (found.status, found.sent) == ("sending", 1)
    client.answers.clear()  # type: ignore[attr-defined]
    await schedule.tick()
    await schedule.tick()
    assert [token for token, _ in outbox].count(phone("fine")) == 1
    found = await PushBroadcast.get(doc.id)
    assert found is not None and (found.status, found.sent, found.failed) == ("done", 2, 1)
    assert await PushDevice.find_all().count() == 2


@requires_mongo
async def test_a_second_click_and_a_switched_off_person(
    client: AsyncClient, outbox: list[Any]
) -> None:
    from .test_profile import signed_in

    auth = await signed_in(client, email="push_quiet@test.dev")
    body = {"token": phone("quiet"), "platform": "android", "language": "en"}
    await client.post("/api/v1/push/devices", headers=auth, json=body)
    quiet = {"notifications": NotificationPreferences(push=False).model_dump()}
    assert (await client.patch("/api/v1/users/me", headers=auth, json=quiet)).status_code == 200
    await devices.register(phone("open"), user_id=None, platform="android")
    asked = PushBroadcastInput(request_id=uuid4(), text={"en": EN})
    first, second = [await broadcast.create(asked, admin_id=None) for _ in range(2)]
    assert first.id == second.id
    await schedule.tick()
    assert [token for token, _ in outbox] == [phone("open")]


@requires_mongo
async def test_an_old_unfinished_message_is_closed(client: AsyncClient, outbox: list[Any]) -> None:
    await devices.register(phone("busy"), user_id=None, platform="android")
    client.answers[phone("busy")] = sender.Result("retry", "busy")  # type: ignore[attr-defined]
    doc = await write(en=EN)
    await schedule.tick(datetime.now(UTC) + timedelta(hours=25))
    found = await PushBroadcast.get(doc.id)
    assert found is not None and (found.status, found.failed) == ("done", 1)


@requires_mongo
async def test_only_admins_write_to_everyone(client: AsyncClient) -> None:
    from .test_profile import signed_in

    auth = await signed_in(client, email="push_nobody@test.dev")
    body = {"request_id": str(uuid4()), "text": {"en": EN}}
    for headers, status in ((None, 401), (auth, 403)):
        for path in ("messages", "messages/test"):
            answer = await client.post(f"/api/v1/admin/push/{path}", headers=headers, json=body)
            assert answer.status_code == status
    assert await PushBroadcast.find_all().count() == 0
