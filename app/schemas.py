"""Pydantic schemas for request/response validation."""

from datetime import datetime

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class UserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=80)
    password: str = Field(..., min_length=4, max_length=128)
    avatar_b64: str | None = Field(
        default=None,
        description="Optional data URL or raw base64 JPEG/PNG for profile picture.",
    )

    @field_validator("avatar_b64")
    @classmethod
    def limit_avatar_size(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if len(v) > 900_000:
            raise ValueError("Avatar payload is too large (max ~900k characters).")
        return v


class UserLogin(BaseModel):
    username: str
    password: str


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    created_at: datetime
    avatar_b64: str | None = None
    online: bool = False


class TokenUser(BaseModel):
    """Returned after login/register — client stores user id for API calls."""

    user: UserPublic


class MessageCreate(BaseModel):
    recipient_id: int
    body: str = Field(default="", max_length=8000)
    image_b64: str | None = Field(default=None, max_length=2_000_000)

    @model_validator(mode="after")
    def require_content(self):
        has_text = bool(self.body and self.body.strip())
        has_img = bool(self.image_b64 and self.image_b64.strip())
        if not has_text and not has_img:
            raise ValueError("Message must include text and/or an image.")
        return self


class MessageUpdate(BaseModel):
    body: str = Field(..., min_length=1, max_length=8000)


class MessagePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sender_id: int
    recipient_id: int
    body: str
    image_b64: str | None = None
    edited_at: datetime | None = None
    is_deleted: bool = False
    created_at: datetime


class MessageWithUsernames(MessagePublic):
    sender_username: str
    recipient_username: str


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    target: Literal["en", "ru"]


class TranslateResponse(BaseModel):
    translated: str
    target: str


class QuickRepliesRequest(BaseModel):
    last_message: str = Field(default="", max_length=8000)


class QuickRepliesResponse(BaseModel):
    suggestions: list[str]


class TypingPing(BaseModel):
    peer_id: int
