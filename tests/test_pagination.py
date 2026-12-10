"""Cursor pagination.

The helper is checked on its own first (cursors, scopes, bad input), then each
kind of listing against a real database: walking every page must return every
item exactly once and in order, items that share a timestamp must not be lost
between pages, and a request without paging must still answer the way old app
builds expect.
"""

from datetime import timedelta

import pytest
from beanie import PydanticObjectId
from bson import ObjectId
from httpx import AsyncClient

from app.core.exceptions import BadRequestError
from app.core.pagination import (
    HAS_MORE_HEADER,
    NEXT_CURSOR_HEADER,
    Keyset,
    PageRequest,
    offset_page,
)
from app.core.security import decode_token
from app.models.base import utcnow
from tests.test_astrologer import make_admin
from tests.test_chat import ask, make_astrologer, sent_mail, signed_in  # noqa: F401

P = "/api/v1"
pytestmark = pytest.mark.usefixtures("fake_firebase")


# ------------------------------------------------------------------ the helper
def test_a_cursor_round_trips_and_is_bound_to_its_listing() -> None:
    keyset = Keyset(field="created_at", direction=-1, scope="support:mine")
    when = utcnow()
    oid = ObjectId()

    value, doc_id = keyset.decode(keyset.encode(when, oid))
    assert value == when
    assert doc_id == oid

    other = Keyset(field="created_at", direction=-1, scope="reviews:mine")
    with pytest.raises(BadRequestError):
        other.decode(keyset.encode(when, oid))


@pytest.mark.parametrize("cursor", ["not-base64!!", "e30", "W10", "eyJzIjoxfQ", "x" * 600])
def test_a_malformed_cursor_is_a_bad_request(cursor: str) -> None:
    keyset = Keyset(field="created_at", direction=-1, scope="support:mine")
    with pytest.raises(BadRequestError):
        keyset.after(cursor)


def test_after_reads_past_the_cursor_in_page_order() -> None:
    oid = ObjectId()
    when = utcnow()
    newest_first = Keyset(field="created_at", direction=-1, scope="s")
    soonest_first = Keyset(field="created_at", direction=1, scope="s")

    down = newest_first.after(newest_first.encode(when, oid))
    up = soonest_first.after(soonest_first.encode(when, oid))

    assert down == {
        "$or": [{"created_at": {"$lt": when}}, {"created_at": when, "_id": {"$lt": oid}}]
    }
    assert up == {
        "$or": [{"created_at": {"$gt": when}}, {"created_at": when, "_id": {"$gt": oid}}]
    }


def test_a_request_without_paging_is_legacy() -> None:
    assert PageRequest().legacy
    assert PageRequest().size(200) == 200
    assert not PageRequest(limit=5).legacy
    assert PageRequest(limit=5).size(200) == 5
    assert PageRequest(cursor="abc").size(200) == 20


def test_offset_paging_walks_a_list_once() -> None:
    items = list(range(7))
    seen: list[int] = []
    page = PageRequest(limit=3)
    while True:
        result = offset_page(items, page, scope="blacklist")
        seen.extend(result.items)
        if not result.has_more:
            assert result.next_cursor is None
            break
        page = PageRequest(limit=3, cursor=result.next_cursor)
    assert seen == items

    legacy = offset_page(items, PageRequest(), scope="blacklist", legacy_cap=5)
    assert legacy.items == [0, 1, 2, 3, 4]
    assert legacy.has_more

    with pytest.raises(BadRequestError):
        offset_page(items, PageRequest(cursor=legacy.next_cursor), scope="other")


# ------------------------------------------------------------------ the database
def _user_id(auth: dict) -> PydanticObjectId:
    return PydanticObjectId(decode_token(auth["Authorization"].removeprefix("Bearer "))["sub"])


async def _walk(client: AsyncClient, url: str, auth: dict, limit: int) -> list[dict]:
    """Every page, following `X-Next-Cursor`, failing on any repeated item."""
    seen: list[dict] = []
    cursor = None
    for _ in range(100):
        params = {"limit": limit, **({"cursor": cursor} if cursor else {})}
        res = await client.get(url, headers=auth, params=params)
        assert res.status_code == 200, res.text
        body = res.json()["data"]
        items = body["messages"] if isinstance(body, dict) else body
        assert len(items) <= limit
        seen.extend(items)
        if res.headers[HAS_MORE_HEADER] != "true":
            assert NEXT_CURSOR_HEADER not in res.headers
            return seen
        cursor = res.headers[NEXT_CURSOR_HEADER]
    raise AssertionError("paging never ended")


async def test_support_tickets_page_newest_first_without_losing_ties(client: AsyncClient) -> None:
    from app.models.support import SupportTicket

    auth = await signed_in(client, "pager@test.dev")
    uid = _user_id(auth)
    base = utcnow().replace(microsecond=0)
    # Two pairs share a timestamp: a cursor on the time alone would drop one.
    stamps = [base, base, base - timedelta(minutes=1), base - timedelta(minutes=2),
              base - timedelta(minutes=2), base - timedelta(minutes=3), base - timedelta(minutes=4)]
    for i, when in enumerate(stamps):
        ticket = SupportTicket(
            ticket_number=f"T-PAGE-{i}", name="Pager", email="pager@test.dev",
            subject=f"Subject {i}", message="Help", user_id=uid,
        )
        await ticket.insert()
        # Set after insert: the insert hook stamps the current time.
        await SupportTicket.find_one(SupportTicket.id == ticket.id).update(
            {"$set": {"created_at": when}}
        )

    paged = await _walk(client, f"{P}/support/mine", auth, limit=2)
    assert len(paged) == 7
    assert len({t["id"] for t in paged}) == 7
    created = [t["created_at"] for t in paged]
    assert created == sorted(created, reverse=True)

    legacy = await client.get(f"{P}/support/mine", headers=auth)
    assert [t["id"] for t in legacy.json()["data"]] == [t["id"] for t in paged]
    assert legacy.headers[HAS_MORE_HEADER] == "false"

    stranger = await signed_in(client, "other@test.dev")
    theirs = await client.get(f"{P}/support/mine", headers=stranger)
    assert theirs.json()["data"] == []

    bad = await client.get(f"{P}/support/mine", headers=auth, params={"cursor": "garbage"})
    assert bad.status_code == 400
    assert bad.json()["error_code"] == "invalid_cursor"

    too_big = await client.get(f"{P}/support/mine", headers=auth, params={"limit": 101})
    assert too_big.status_code == 422


async def test_appointments_keep_their_old_order_unpaged_and_page_newest_first(
    client: AsyncClient,
) -> None:
    from app.models.appointment import Appointment
    from app.models.enums import AppointmentStatus

    auth = await signed_in(client, "booker@test.dev")
    uid = _user_id(auth)
    astro = PydanticObjectId()
    base = utcnow().replace(microsecond=0) - timedelta(days=10)
    for day in range(5):
        start = base + timedelta(days=day)
        await Appointment(
            astrologer_id=astro, astrologer_user_id=PydanticObjectId(), user_id=uid,
            starts_at=start, ends_at=start + timedelta(minutes=30), minutes=30,
            # Past sessions: only one *booked* appointment is allowed per user.
            status=AppointmentStatus.COMPLETED,
        ).insert()

    legacy = (await client.get(f"{P}/appointments/mine", headers=auth)).json()["data"]
    starts = [a["starts_at"] for a in legacy]
    assert starts == sorted(starts)  # soonest first, as old app builds expect

    paged = await _walk(client, f"{P}/appointments/mine", auth, limit=2)
    assert [a["starts_at"] for a in paged] == sorted(starts, reverse=True)


async def test_a_long_chat_sends_its_newest_messages_and_pages_back(
    client: AsyncClient, sent_mail: list, monkeypatch: pytest.MonkeyPatch  # noqa: F811
) -> None:
    from app.models.chat import ChatMessage
    from app.services import messages as message_service

    admin = await make_admin(client)
    profile, astro = await make_astrologer(client, admin, sent_mail)
    user = await signed_in(client)
    chat_id = (await ask(client, user, profile["id"])).json()["data"]["chat"]["id"]
    await client.post(f"{P}/chats/{chat_id}/accept", headers=astro)

    base = utcnow().replace(microsecond=0)
    for i in range(7):
        await ChatMessage(
            session_id=PydanticObjectId(chat_id), sender_id=_user_id(user),
            text=f"m{i}", sent_at=base + timedelta(seconds=i),
        ).insert()

    # The cap used to keep the oldest messages and drop the newest.
    monkeypatch.setattr(message_service, "MAX_MESSAGES_RETURNED", 5)
    legacy = (await client.get(f"{P}/chats/{chat_id}/messages", headers=user)).json()["data"]
    assert [m["text"] for m in legacy["messages"]] == ["m2", "m3", "m4", "m5", "m6"]
    assert legacy["has_more"] is True

    first = await client.get(f"{P}/chats/{chat_id}/messages", headers=user, params={"limit": 3})
    body = first.json()["data"]
    assert [m["text"] for m in body["messages"]] == ["m4", "m5", "m6"]
    assert body["next_cursor"] == first.headers[NEXT_CURSOR_HEADER]

    assert await _walk_pages(client, chat_id, user) == [f"m{i}" for i in range(7)]


async def _walk_pages(client: AsyncClient, chat_id: str, auth: dict) -> list[str]:
    """Scrolls a chat up to the start and returns it in reading order."""
    pages: list[list[str]] = []
    cursor = None
    while True:
        params = {"limit": 3, **({"cursor": cursor} if cursor else {})}
        res = await client.get(f"{P}/chats/{chat_id}/messages", headers=auth, params=params)
        body = res.json()["data"]
        pages.append([m["text"] for m in body["messages"]])
        if not body["has_more"]:
            break
        cursor = body["next_cursor"]
    return [text for page in reversed(pages) for text in page]


async def test_ai_sessions_count_messages_without_loading_them(client: AsyncClient) -> None:
    from app.models.ai_astrologer import AIChatSession, ChatMessageItem

    auth = await signed_in(client, "seeker@test.dev")
    uid = _user_id(auth)
    base = utcnow().replace(microsecond=0)
    for i in range(3):
        session = AIChatSession(
            session_id=f"page-{i}", user_id=uid, title=f"S{i}",
            messages=[ChatMessageItem(role="user", content="hi")] * (i + 1),
        )
        await session.insert()
        await AIChatSession.find_one(AIChatSession.session_id == f"page-{i}").update(
            {"$set": {"updated_at": base + timedelta(minutes=i)}}
        )

    paged = await _walk(client, f"{P}/ai-chat/sessions", auth, limit=2)
    assert [(s["session_id"], s["message_count"]) for s in paged] == [
        ("page-2", 3), ("page-1", 2), ("page-0", 1)
    ]
