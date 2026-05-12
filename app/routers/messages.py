"""Messaging: send, history, search, edit, delete."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.ai_service import build_ai_reply
from app.database import get_db
from app.deps import get_current_user_id, require_user
from app.models import Message

router = APIRouter(prefix="/api/messages", tags=["messages"])


def _message_to_public(db: Session, m: Message) -> schemas.MessageWithUsernames:
    sender = crud.get_user_by_id(db, m.sender_id)
    recipient = crud.get_user_by_id(db, m.recipient_id)
    base = schemas.MessagePublic.model_validate(m)
    return schemas.MessageWithUsernames(
        **base.model_dump(),
        sender_username=sender.username if sender else "?",
        recipient_username=recipient.username if recipient else "?",
    )


@router.post("", response_model=schemas.MessageWithUsernames, status_code=status.HTTP_201_CREATED)
def send_message(
    payload: schemas.MessageCreate,
    db: Session = Depends(get_db),
    current_id: int = Depends(get_current_user_id),
):
    require_user(db, current_id)
    recipient = crud.get_user_by_id(db, payload.recipient_id)
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient not found.")
    if payload.recipient_id == current_id:
        raise HTTPException(status_code=400, detail="Cannot send a message to yourself.")

    has_img = bool(payload.image_b64 and payload.image_b64.strip())
    msg = crud.create_message(
        db,
        current_id,
        payload.recipient_id,
        payload.body,
        image_b64=payload.image_b64,
    )

    if recipient.username == crud.get_ai_assistant_username():
        reply_body = build_ai_reply(payload.body or "", has_image=has_img)
        crud.create_message(db, recipient.id, current_id, reply_body)
        db.refresh(msg)

    return _message_to_public(db, msg)


@router.patch("/{message_id}", response_model=schemas.MessageWithUsernames)
def edit_message(
    message_id: int,
    payload: schemas.MessageUpdate,
    db: Session = Depends(get_db),
    current_id: int = Depends(get_current_user_id),
):
    require_user(db, current_id)
    updated = crud.update_message_body(db, message_id, current_id, payload.body)
    if not updated:
        raise HTTPException(status_code=404, detail="Message not found or not editable.")
    return _message_to_public(db, updated)


@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_message(
    message_id: int,
    db: Session = Depends(get_db),
    current_id: int = Depends(get_current_user_id),
):
    require_user(db, current_id)
    if not crud.soft_delete_message(db, message_id, current_id):
        raise HTTPException(status_code=404, detail="Message not found or already deleted.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/conversation/{other_user_id}", response_model=list[schemas.MessageWithUsernames])
def get_conversation(
    other_user_id: int,
    q: str | None = Query(default=None, description="Search text inside this conversation only"),
    db: Session = Depends(get_db),
    current_id: int = Depends(get_current_user_id),
):
    require_user(db, current_id)
    if not crud.get_user_by_id(db, other_user_id):
        raise HTTPException(status_code=404, detail="User not found.")
    if other_user_id == current_id:
        raise HTTPException(status_code=400, detail="Pick another user to open a conversation.")
    rows = crud.conversation_between(db, current_id, other_user_id, search=q)
    return [_message_to_public(db, m) for m in rows]


@router.get("/inbox", response_model=list[schemas.MessageWithUsernames])
def inbox_preview(
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_id: int = Depends(get_current_user_id),
):
    """Recent messages where the current user is sender or recipient."""
    require_user(db, current_id)
    rows = (
        db.query(Message)
        .filter(Message.is_deleted.is_(False))
        .filter((Message.sender_id == current_id) | (Message.recipient_id == current_id))
        .order_by(Message.created_at.desc())
        .limit(limit)
        .all()
    )
    rows.reverse()
    return [_message_to_public(db, m) for m in rows]
