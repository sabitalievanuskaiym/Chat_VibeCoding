"""In-memory typing indicators (ephemeral, per server process)."""

from __future__ import annotations

import time
from typing import Dict, Tuple

Key = Tuple[int, int]  # (from_user_id, to_user_id)
_typing_expiry: Dict[Key, float] = {}
TTL_SEC = 4.0


def mark_typing(from_user_id: int, to_user_id: int) -> None:
    _typing_expiry[(from_user_id, to_user_id)] = time.monotonic() + TTL_SEC


def is_peer_typing_toward(peer_id: int, viewer_id: int) -> bool:
    """True if peer_id is currently marked as typing a message intended for viewer_id."""
    exp = _typing_expiry.get((peer_id, viewer_id))
    if exp is None:
        return False
    if time.monotonic() > exp:
        _typing_expiry.pop((peer_id, viewer_id), None)
        return False
    return True
