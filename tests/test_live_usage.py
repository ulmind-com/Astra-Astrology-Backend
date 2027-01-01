"""The admin's "Live now" numbers."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.main import app
from app.models.enums import UserRole
from app.models.live_usage import LiveUsageHour
from app.services import live_usage, realtime

NOW = datetime(2027, 1, 2, 15, 0, tzinfo=UTC)  # 8:30 PM in India
CHROME = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131 Mobile Safari/537.36"


@pytest.fixture(autouse=True)
def _nobody_here(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(realtime, "_connections", set())
    monkeypatch.setattr(live_usage, "_here", {})
    monkeypatch.setattr(live_usage, "_written", None)


def join(
    source: str, user: str | None = None, role: str | None = None, at: datetime = NOW
) -> realtime.Connection:
    connection = realtime.Connection(None, user, role or ("user" if user else None), source)
    connection.opened_at = at
    realtime.register(connection)
    return connection


@pytest.mark.parametrize(
    ("client", "agent", "source"),
    [
        (None, CHROME, "website"),
        ("admin", CHROME, "admin"),
        ("android", "okhttp/4.12.0", "android"),
        ("web", CHROME, "website"),
        ("made-up", CHROME, "website"),
        # App builds from before `client` was sent.
        (None, "okhttp/4.12.0", "android"),
        (None, None, "ios"),
        (None, "DivinLink/1 CFNetwork/1568 Darwin/24.0", "ios"),
        # Not people.
        (None, "Mozilla/5.0 (compatible; Googlebot/2.1)", "other"),
        ("web", "Mozilla/5.0 HeadlessChrome/131", "other"),
        (None, "python-websockets/13", "other"),
    ],
)
def test_source_of(client: str | None, agent: str | None, source: str) -> None:
    assert live_usage.source_of(client, agent) == source


def test_one_person_counts_once_however_many_tabs() -> None:
    for _ in range(3):
        join("website", "u1")
    join("android", "u1")
    join("ios", "u2")
    join("website")
    join("website")
    join("android")
    snap = live_usage.snapshot(NOW)
    assert (snap.everyone.total, len(snap.everyone.users), snap.everyone.guests) == (5, 2, 3)
    assert (snap.website.total, snap.app.total) == (3, 3)
    assert (snap.android.total, snap.ios.total) == (2, 1)
    assert snap.places == {"u1": {"website", "android"}, "u2": {"ios"}}


def test_the_admin_panel_and_admins_are_not_users() -> None:
    join("admin", "a1", "admin")
    join("admin", "s1", "astrologer")
    join("website", "a1", "super_admin")
    join("other")
    assert live_usage.snapshot(NOW).everyone.total == 0


def test_a_short_drop_does_not_restart_the_clock() -> None:
    first = join("android", "u1", at=NOW)
    live_usage.snapshot(NOW)
    realtime.unregister(first)
    back = NOW + timedelta(seconds=60)
    second = join("android", "u1", at=back)
    live_usage.snapshot(back)
    assert live_usage._here["u1"][0] == NOW

    realtime.unregister(second)
    later = back + timedelta(minutes=10)
    live_usage.snapshot(later)
    assert live_usage._here == {}
    join("android", "u1", at=later)
    live_usage.snapshot(later)
    assert live_usage._here["u1"][0] == later


class FakeHours:
    """Just enough of MongoDB for the two updates `record` makes."""

    def __init__(self) -> None:
        self.docs: dict[datetime, dict[str, Any]] = {}
        self.writes = 0

    async def update_one(
        self, query: dict[str, Any], change: dict[str, Any], upsert: bool = False
    ) -> None:
        self.writes += 1
        doc = self.docs.get(query["hour"])
        if doc is None:
            if not upsert:
                return
            doc = self.docs[query["hour"]] = {**change["$setOnInsert"]}
        elif "peak_total" in query and not doc["peak_total"] < query["peak_total"]["$lt"]:
            return
        doc.update(change.get("$set", {}))
        for name, value in change.get("$max", {}).items():
            doc[name] = max(doc.get(name, value), value)


@pytest.fixture
def hours(monkeypatch: pytest.MonkeyPatch) -> FakeHours:
    fake = FakeHours()
    monkeypatch.setattr(LiveUsageHour, "get_pymongo_collection", classmethod(lambda _: fake))
    return fake


async def test_record_keeps_the_highest_and_writes_only_on_a_rise(hours: FakeHours) -> None:
    hour = datetime(2027, 1, 2, 14, 30, tzinfo=UTC)  # 8 PM in India
    people = [join("website"), join("website"), join("android", "u1")]
    assert await live_usage.record(live_usage.snapshot(NOW))
    writes = hours.writes
    realtime.unregister(people[0])
    assert not await live_usage.record(live_usage.snapshot(NOW + timedelta(seconds=20)))
    assert hours.writes == writes
    assert hours.docs[hour]["peak_total"] == 3
    assert hours.docs[hour]["peak_at"] == NOW

    # The App rises while the total does not: the peak's time stays.
    join("ios", "u2")
    assert await live_usage.record(live_usage.snapshot(NOW + timedelta(seconds=40)))
    doc = hours.docs[hour]
    assert (doc["peak_total"], doc["peak_website"], doc["peak_app"]) == (3, 2, 2)
    assert doc["peak_at"] == NOW


async def test_a_restart_does_not_lower_the_hour(
    hours: FakeHours, monkeypatch: pytest.MonkeyPatch
) -> None:
    people = [join("website") for _ in range(4)]
    await live_usage.record(live_usage.snapshot(NOW))
    monkeypatch.setattr(live_usage, "_written", None)
    for connection in people[1:]:
        realtime.unregister(connection)
    await live_usage.record(live_usage.snapshot(NOW + timedelta(minutes=1)))
    (doc,) = hours.docs.values()
    assert (doc["peak_total"], doc["peak_website"], doc["peak_at"]) == (4, 4, NOW)


def test_the_socket_is_counted_while_it_is_open() -> None:
    http = TestClient(app)
    with http.websocket_connect("/api/v1/live", headers={"user-agent": "okhttp/4.12.0"}) as ws:
        assert ws.receive_json()["type"] == "ready"
        assert live_usage.snapshot().android.guests == 1
    with http.websocket_connect("/api/v1/live?client=admin", headers={"user-agent": CHROME}) as ws:
        assert ws.receive_json()["type"] == "ready"
        assert live_usage.snapshot().everyone.total == 0
    assert realtime.connection_count() == 0


@pytest.fixture
def panel(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    async def names(ids: list[str]) -> dict[str, str]:
        return {"u1": "Test Person"} if "u1" in ids else {}

    async def today(snap: live_usage.Snapshot) -> live_usage.LiveTodayOut:
        return live_usage.LiveTodayOut(peak_total=snap.everyone.total, peak_at=snap.now)

    monkeypatch.setattr(live_usage, "_names", names)
    monkeypatch.setattr(live_usage, "_today", today)
    yield TestClient(app)
    app.dependency_overrides.pop(get_current_user, None)


def test_the_panel(panel: TestClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(role=UserRole.ADMIN)
    now = datetime.now(UTC)  # the page is asked for the real present
    join("website", "u1", at=now - timedelta(minutes=5))
    join("android", "u2", at=now - timedelta(minutes=4))
    join("website")
    data = panel.get("/api/v1/admin/live-users").json()["data"]
    assert (data["total"], data["signed_in"], data["guests"]) == (3, 2, 1)
    assert data["website"] == {"total": 2, "signed_in": 1, "guests": 1}
    assert data["app"] == {"total": 1, "signed_in": 1, "guests": 0, "android": 1, "ios": 0}
    # Newest first; an account with no name still has a row.
    assert [(u["name"], u["on"]) for u in data["users"]] == [
        ("User", ["android"]),
        ("Test Person", ["website"]),
    ]


def test_the_panel_is_for_admins_only(panel: TestClient) -> None:
    assert panel.get("/api/v1/admin/live-users").status_code == 401
    for role in (UserRole.USER, UserRole.ASTROLOGER):
        app.dependency_overrides[get_current_user] = lambda role=role: SimpleNamespace(role=role)
        assert panel.get("/api/v1/admin/live-users").status_code == 403
