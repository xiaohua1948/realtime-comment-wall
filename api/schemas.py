from pydantic import BaseModel, ConfigDict


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    nickname: str
    color: str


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
