"""Database access helpers — kept small for tests and clarity."""

from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import Message, User


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.query(User).filter(User.username == username).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def create_user(
    db: Session,
    username: str,
    password_hash: str,
    avatar_b64: str | None = None,
) -> User:
    user = User(username=username, password_hash=password_hash, avatar_b64=avatar_b64)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def touch_last_seen(db: Session, user_id: int) -> None:
    user = get_user_by_id(db, user_id)
    if not user:
        return
    user.last_seen_at = datetime.now(timezone.utc)
    db.add(user)
    db.commit()


def list_users(db: Session, search: str | None = None) -> list[User]:
    q = db.query(User).order_by(User.username.asc())
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(User.username.ilike(term))
    return q.all()


def create_message(
    db: Session,
    sender_id: int,
    recipient_id: int,
    body: str,
    image_b64: str | None = None,
) -> Message:
    clean_body = body.strip() if body else ""
    msg = Message(sender_id=sender_id, recipient_id=recipient_id, body=clean_body, image_b64=image_b64)
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def get_message_if_participant(db: Session, message_id: int, user_id: int) -> Message | None:
    m = db.query(Message).filter(Message.id == message_id).first()
    if not m or m.is_deleted:
        return None
    if m.sender_id != user_id and m.recipient_id != user_id:
        return None
    return m


def update_message_body(db: Session, message_id: int, user_id: int, new_body: str) -> Message | None:
    m = db.query(Message).filter(Message.id == message_id, Message.sender_id == user_id).first()
    if not m or m.is_deleted:
        return None
    m.body = new_body.strip()
    m.edited_at = datetime.now(timezone.utc)
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


def soft_delete_message(db: Session, message_id: int, user_id: int) -> bool:
    m = db.query(Message).filter(Message.id == message_id, Message.sender_id == user_id).first()
    if not m or m.is_deleted:
        return False
    m.is_deleted = True
    m.body = ""
    m.image_b64 = None
    db.add(m)
    db.commit()
    return True


def conversation_between(
    db: Session,
    user_a_id: int,
    user_b_id: int,
    search: str | None = None,
) -> list[Message]:
    """All non-deleted messages between two users, oldest first."""
    q = (
        db.query(Message)
        .filter(Message.is_deleted.is_(False))
        .filter(
            or_(
                (Message.sender_id == user_a_id) & (Message.recipient_id == user_b_id),
                (Message.sender_id == user_b_id) & (Message.recipient_id == user_a_id),
            )
        )
        .order_by(Message.created_at.asc())
    )
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.filter(Message.body.ilike(term))
    return q.all()


def get_ai_assistant_username() -> str:
    return "AI Assistant"
