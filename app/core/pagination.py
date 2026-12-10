"""Cursor pagination for lists that grow without end.

Every list here belongs to one person (their appointments, tickets, reviews…),
so the list keeps growing for as long as they use the app. Reading all of it on
every request gets slower each month, so these endpoints now return one page.

**Keyset, not skip.** A page is "the next N after this item", found through an
index on ``(owner, sort field, _id)``. Page 500 costs what page 1 costs, and a
new item arriving while someone scrolls cannot shift the pages and make them see
one item twice or skip one. ``_id`` breaks ties between items with the same
timestamp.

**Old app builds keep working.** Released mobile builds call these endpoints
without ``limit`` or ``cursor`` and expect the full list, in the order it always
had. A request without either gets that: the same order, but at most
``legacy_cap`` items. The newest are kept, so a user with more history than
that loses only the oldest. ``X-Has-More`` tells a newer client there is more.

**Response shape is unchanged.** ``data`` is still the list. Paging state goes in
headers (``X-Next-Cursor``, ``X-Has-More``), so no client that reads ``data``
breaks. Endpoints whose ``data`` is an object also carry it in the body.

A cursor is opaque base64 JSON: the sort field's value and ``_id`` of the last
item sent, plus the listing it belongs to. It is not signed and need not be:
every query still filters on the signed-in owner, so an edited cursor can only
move within that person's own list. A malformed one, or one from another
listing, is a 400.
"""

from __future__ import annotations

import base64
import binascii
import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, Query, Response

from app.core.exceptions import BadRequestError

#: Largest page a client may ask for.
MAX_PAGE_SIZE = 100
#: Page size when a client sends a cursor but no limit.
DEFAULT_PAGE_SIZE = 20
#: Most items a request with neither limit nor cursor gets (old app builds).
DEFAULT_LEGACY_CAP = 200

NEXT_CURSOR_HEADER = "X-Next-Cursor"
HAS_MORE_HEADER = "X-Has-More"
PAGINATION_HEADERS = (NEXT_CURSOR_HEADER, HAS_MORE_HEADER)

_MAX_CURSOR_LENGTH = 512


@dataclass(frozen=True, slots=True)
class PageRequest:
    """What the client asked for. ``legacy`` means it sent neither parameter."""

    limit: int | None = None
    cursor: str | None = None

    @property
    def legacy(self) -> bool:
        return self.limit is None and self.cursor is None

    def size(self, legacy_cap: int) -> int:
        if self.legacy:
            return legacy_cap
        return self.limit or DEFAULT_PAGE_SIZE


def page_params(
    limit: Annotated[
        int | None,
        Query(
            ge=1,
            le=MAX_PAGE_SIZE,
            description=(
                "Page size. Send it (or `cursor`) to page through the list; without "
                "either, the endpoint answers as it always did, capped."
            ),
        ),
    ] = None,
    cursor: Annotated[
        str | None,
        Query(
            max_length=_MAX_CURSOR_LENGTH,
            description="The `X-Next-Cursor` header of the previous page.",
        ),
    ] = None,
) -> PageRequest:
    """FastAPI dependency: ``page: Annotated[PageRequest, Depends(page_params)]``."""
    return PageRequest(limit=limit, cursor=cursor or None)


#: Use as a handler parameter: ``page: PageQuery``.
PageQuery = Annotated[PageRequest, Depends(page_params)]


@dataclass(slots=True)
class Page[T]:
    items: list[T]
    next_cursor: str | None
    has_more: bool

    def apply_headers(self, response: Response) -> None:
        apply_page_headers(response, self.next_cursor, self.has_more)


def apply_page_headers(response: Response, next_cursor: str | None, has_more: bool) -> None:
    response.headers[HAS_MORE_HEADER] = "true" if has_more else "false"
    if next_cursor:
        response.headers[NEXT_CURSOR_HEADER] = next_cursor


def _bad_cursor() -> BadRequestError:
    return BadRequestError(
        "That page link is no longer valid. Reload the list from the start.",
        error_code="invalid_cursor",
    )


def _encode(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, separators=(",", ":"), default=str).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _decode(cursor: str) -> dict[str, Any]:
    if len(cursor) > _MAX_CURSOR_LENGTH:
        raise _bad_cursor()
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        payload = json.loads(raw)
    except (binascii.Error, ValueError, UnicodeDecodeError) as exc:
        raise _bad_cursor() from exc
    if not isinstance(payload, dict):
        raise _bad_cursor()
    return payload


# ---------------------------------------------------------------- keyset paging
@dataclass(frozen=True, slots=True)
class Keyset:
    """How one listing is ordered.

    ``field`` must be set on every document (``created_at``, ``starts_at``…):
    a missing value would sort before every other and make a cursor skip it.
    ``direction`` is the order pages are read in: -1 newest first.
    ``scope`` names the listing, so a cursor from one list is refused by another.
    """

    field: str
    direction: int
    scope: str
    kind: str = "datetime"  # "datetime" | "str" | "int"

    def sort(self) -> list[tuple[str, int]]:
        return [(self.field, self.direction), ("_id", self.direction)]

    def _tag(self) -> str:
        return f"{self.scope}:{self.field}:{self.direction}"

    def encode(self, value: Any, doc_id: Any) -> str:
        if isinstance(value, datetime):
            value = value.isoformat()
        return _encode({"s": self._tag(), "v": value, "i": str(doc_id)})

    def decode(self, cursor: str) -> tuple[Any, ObjectId]:
        payload = _decode(cursor)
        if payload.get("s") != self._tag():
            raise _bad_cursor()
        try:
            doc_id = ObjectId(str(payload.get("i")))
        except (InvalidId, TypeError) as exc:
            raise _bad_cursor() from exc
        raw = payload.get("v")
        try:
            if self.kind == "datetime":
                value: Any = datetime.fromisoformat(str(raw))
            elif self.kind == "int":
                value = int(raw)
            else:
                if not isinstance(raw, str):
                    raise ValueError
                value = raw
        except (TypeError, ValueError) as exc:
            raise _bad_cursor() from exc
        return value, doc_id

    def after(self, cursor: str) -> dict[str, Any]:
        """The Mongo filter for "everything after this cursor", in page order."""
        value, doc_id = self.decode(cursor)
        op = "$lt" if self.direction < 0 else "$gt"
        return {
            "$or": [
                {self.field: {op: value}},
                {self.field: value, "_id": {op: doc_id}},
            ]
        }


async def keyset_page[T](
    model: Any,
    filters: Sequence[Any],
    keyset: Keyset,
    page: PageRequest,
    *,
    legacy_cap: int = DEFAULT_LEGACY_CAP,
    legacy_reverse: bool = False,
    page_reverse: bool = False,
    projection: Any = None,
) -> Page[T]:
    """One page of ``model.find(*filters)``.

    Reads ``size + 1`` documents to learn whether another page exists without a
    separate count. ``legacy_reverse`` / ``page_reverse`` flip a page after it
    is read, for lists whose screen order is the opposite of the read order (a
    chat reads newest first but shows oldest at the top).
    """
    size = page.size(legacy_cap)
    query_filters = list(filters)
    if page.cursor:
        query_filters.append(keyset.after(page.cursor))

    query = model.find(*query_filters)
    if projection is not None:
        query = query.project(projection)
    rows = await query.sort(keyset.sort()).limit(size + 1).to_list()

    has_more = len(rows) > size
    rows = rows[:size]
    next_cursor = None
    if has_more and rows:
        last = rows[-1]
        next_cursor = keyset.encode(_field_value(last, keyset.field), last.id)

    if (legacy_reverse if page.legacy else page_reverse):
        rows.reverse()
    return Page(items=rows, next_cursor=next_cursor, has_more=has_more)


def _field_value(doc: Any, dotted: str) -> Any:
    value = doc
    for part in dotted.split("."):
        value = value.get(part) if isinstance(value, dict) else getattr(value, part)
    return value


# ---------------------------------------------------------------- offset paging
def offset_page[T](
    items: Sequence[T],
    page: PageRequest,
    *,
    scope: str,
    legacy_cap: int = DEFAULT_LEGACY_CAP,
) -> Page[T]:
    """Pages a list that is already in memory and small by nature.

    For lists stored inside one document (an astrologer's blacklist), where
    there is no collection to run a keyset query on. The cursor is a position.
    """
    start = 0
    if page.cursor:
        payload = _decode(page.cursor)
        if payload.get("s") != scope:
            raise _bad_cursor()
        try:
            start = int(payload.get("o"))
        except (TypeError, ValueError) as exc:
            raise _bad_cursor() from exc
        if start < 0:
            raise _bad_cursor()
    size = page.size(legacy_cap)
    chunk = list(items[start : start + size])
    has_more = start + size < len(items)
    next_cursor = _encode({"s": scope, "o": start + size}) if has_more else None
    return Page(items=chunk, next_cursor=next_cursor, has_more=has_more)


__all__ = [
    "DEFAULT_LEGACY_CAP",
    "DEFAULT_PAGE_SIZE",
    "HAS_MORE_HEADER",
    "MAX_PAGE_SIZE",
    "NEXT_CURSOR_HEADER",
    "PAGINATION_HEADERS",
    "Keyset",
    "Page",
    "PageQuery",
    "PageRequest",
    "apply_page_headers",
    "keyset_page",
    "offset_page",
    "page_params",
]
