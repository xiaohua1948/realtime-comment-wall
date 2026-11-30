from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=20)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    nickname: str | None = Field(default=None, max_length=32)


class RegisterVerifyIn(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class LoginIn(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    user: UserOut
    token: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: str
    nickname: str
    color: str
    avatarUrl: str = ""
    bio: str = ""


class ProfileIn(BaseModel):
    nickname: str = Field(min_length=1, max_length=20)
    bio: str = Field(default="", max_length=60)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    authorId: str
    content: str
    x: float
    y: float
    mood: str
    likeCount: int = 0
    likedByMe: bool = False
    createdAt: int
    updatedAt: int


# ---- Socket.IO 事件载荷（服务端权威校验） ----

class CommentCreateIn(BaseModel):
    content: str = Field(max_length=200)
    x: float
    y: float


class CommentUpdateIn(BaseModel):
    id: str = Field(min_length=1)
    content: str = Field(max_length=200)


class CommentMoveIn(BaseModel):
    id: str = Field(min_length=1)
    x: float
    y: float


class CommentLikeIn(BaseModel):
    id: str = Field(min_length=1)
    liked: bool
