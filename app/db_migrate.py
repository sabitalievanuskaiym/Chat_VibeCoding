"""Lightweight SQLite ALTERs for existing exam databases (adds new columns safely)."""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def ensure_schema(engine: Engine) -> None:
    insp = inspect(engine)
    if not insp.has_table("users"):
        return

    alters: list[str] = []
    uc = {c["name"] for c in insp.get_columns("users")}
    if "avatar_b64" not in uc:
        alters.append("ALTER TABLE users ADD COLUMN avatar_b64 TEXT")
    if "last_seen_at" not in uc:
        alters.append("ALTER TABLE users ADD COLUMN last_seen_at TIMESTAMP")

    if insp.has_table("messages"):
        mc = {c["name"] for c in insp.get_columns("messages")}
        if "image_b64" not in mc:
            alters.append("ALTER TABLE messages ADD COLUMN image_b64 TEXT")
        if "edited_at" not in mc:
            alters.append("ALTER TABLE messages ADD COLUMN edited_at TIMESTAMP")
        if "is_deleted" not in mc:
            alters.append("ALTER TABLE messages ADD COLUMN is_deleted INTEGER NOT NULL DEFAULT 0")

    if not alters:
        return
    with engine.begin() as conn:
        for stmt in alters:
            conn.execute(text(stmt))
