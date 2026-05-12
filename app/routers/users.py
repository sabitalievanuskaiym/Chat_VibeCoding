"""User registration, listing, and search."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db
from app.security import hash_password
from app.user_view import user_public

router = APIRouter(prefix="/api/users", tags=["users"])


@router.post("/register", response_model=schemas.TokenUser, status_code=status.HTTP_201_CREATED)
def register_user(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    if crud.get_user_by_username(db, payload.username):
        raise HTTPException(status_code=400, detail="Username already taken.")
    user = crud.create_user(
        db,
        payload.username,
        hash_password(payload.password),
        avatar_b64=payload.avatar_b64,
    )
    return schemas.TokenUser(user=user_public(user))


@router.get("", response_model=list[schemas.UserPublic])
def list_users(
    search: str | None = Query(
        default=None,
        description="Optional filter: usernames containing this substring (case-insensitive)",
    ),
    db: Session = Depends(get_db),
):
    return [user_public(u) for u in crud.list_users(db, search)]


@router.get("/search", response_model=list[schemas.UserPublic])
def search_users(
    q: str = Query(..., min_length=1, description="Search term for username"),
    db: Session = Depends(get_db),
):
    return [user_public(u) for u in crud.list_users(db, q)]
