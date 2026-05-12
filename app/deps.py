"""Shared auth helpers."""

from fastapi import Header, HTTPException, status
from sqlalchemy.orm import Session

from app import crud


def get_current_user_id(x_user_id: str | None = Header(default=None, alias="X-User-Id")) -> int:
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-User-Id header (log in from the UI).",
        )
    try:
        return int(x_user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-User-Id must be an integer.",
        ) from exc


def require_user(db: Session, user_id: int):
    user = crud.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")
    return user
