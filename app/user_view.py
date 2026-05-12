"""Build `UserPublic` with derived `online` flag (not stored on the ORM row)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models import User
from app.schemas import UserPublic

ONLINE_WINDOW_SEC = 45


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_online(last_seen_at: datetime | None) -> bool:
    if last_seen_at is None:
        return False
    return datetime.now(timezone.utc) - _as_utc(last_seen_at) < timedelta(seconds=ONLINE_WINDOW_SEC)


def user_public(u: User) -> UserPublic:
    return UserPublic(
        id=u.id,
        username=u.username,
        created_at=u.created_at,
        avatar_b64=u.avatar_b64,
        online=is_online(u.last_seen_at),
    )
