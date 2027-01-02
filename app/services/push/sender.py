"""Hands notifications to Firebase, which takes them to the phones. Free of charge."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from firebase_admin import exceptions, messaging

from app.services import firebase
from app.services.push.messages import Message

#: Firebase's library opens one thread per message, and this server is small.
BATCH = 25
#: A phone that is off gets it when it comes back, but not the next day.
KEEP_FOR = timedelta(hours=10)
#: What an admin writes is not tied to the day.
KEEP_CUSTOM_FOR = timedelta(days=3)
#: Made by the App, with its own sound: see its lib/notifications.ts. An App too
#: old to have it uses another of its channels, which also has one.
CHANNEL = "updates"
#: Android 7 has no channels: there, the message itself names the sound.
SOUND = "notification"
COLOUR = "#f39419"

Outcome = Literal["sent", "dead", "retry", "failed"]


@dataclass(frozen=True)
class Result:
    outcome: Outcome
    error: str | None = None


def is_ready() -> bool:
    return firebase.is_enabled()


def _build(token: str, message: Message) -> messaging.Message:
    custom = message.kind == "custom"
    return messaging.Message(
        token=token,
        notification=messaging.Notification(title=message.title, body=message.body),
        data={"url": message.url, "kind": message.kind},
        android=messaging.AndroidConfig(
            priority="high",
            ttl=KEEP_CUSTOM_FOR if custom else KEEP_FOR,
            collapse_key=None if custom else message.kind,
            notification=messaging.AndroidNotification(
                channel_id=CHANNEL,
                sound=SOUND,
                priority="high",
                color=COLOUR,
                # Today's takes the place of yesterday's unread one. An admin's
                # messages never replace each other.
                tag=f"divinlink-{message.topic if custom else message.kind}",
            ),
        ),
    )


def _read(error: Exception | None) -> Result:
    if error is None:
        return Result("sent")
    text = f"{type(error).__name__}: {error}"[:300]
    if isinstance(error, messaging.UnregisteredError | messaging.SenderIdMismatchError):
        return Result("dead", text)
    if (
        isinstance(error, exceptions.InvalidArgumentError)
        and "registration token" in str(error).lower()
    ):
        return Result("dead", text)
    if isinstance(
        error,
        exceptions.UnavailableError
        | exceptions.InternalError
        | exceptions.ResourceExhaustedError
        | exceptions.DeadlineExceededError
        | exceptions.UnknownError,
    ):
        return Result("retry", text)
    return Result("failed", text)


async def send(items: list[tuple[str, Message]]) -> list[Result]:
    """One result for each (token, message), in order. Never raises."""
    results: list[Result] = []
    for start in range(0, len(items), BATCH):
        part = items[start : start + BATCH]
        try:
            answer = await asyncio.to_thread(
                messaging.send_each, [_build(token, m) for token, m in part], app=firebase.get_app()
            )
            results.extend(_read(r.exception) for r in answer.responses)
        except Exception as exc:  # noqa: BLE001 - one bad batch must not stop the rest
            results.extend([_read(exc)] * len(part))
    return results
