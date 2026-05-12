"""Heartbeat + typing indicators."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app import crud, presence_store
from app.database import get_db
from app.deps import get_current_user_id, require_user
from app.schemas import TypingPing

router = APIRouter(prefix="/api/presence", tags=["presence"])


@router.post("/heartbeat", status_code=status.HTTP_204_NO_CONTENT)
def heartbeat(db: Session = Depends(get_db), current_id: int = Depends(get_current_user_id)):
    require_user(db, current_id)
    crud.touch_last_seen(db, current_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/typing", status_code=status.HTTP_204_NO_CONTENT)
def typing_ping(
    payload: TypingPing,
    db: Session = Depends(get_db),
    current_id: int = Depends(get_current_user_id),
):
    require_user(db, current_id)
    peer = crud.get_user_by_id(db, payload.peer_id)
    if not peer:
        raise HTTPException(status_code=404, detail="Peer not found.")
    if payload.peer_id == current_id:
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    presence_store.mark_typing(current_id, payload.peer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/typing-from/{peer_id}")
def typing_from_peer(
    peer_id: int,
    db: Session = Depends(get_db),
    current_id: int = Depends(get_current_user_id),
):
    """True if `peer_id` is currently typing toward the signed-in user."""
    require_user(db, current_id)
    if not crud.get_user_by_id(db, peer_id):
        raise HTTPException(status_code=404, detail="User not found.")
    return {"typing": presence_store.is_peer_typing_toward(peer_id, current_id)}
