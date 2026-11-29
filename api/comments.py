"""评论领域服务：新增/编辑/移动/点赞的持久化与串行化。

服务端为权威数据源：所有写操作在此完成校验与落库，Socket.IO 层只负责事件转发。
"""

from __future__ import annotations

import time
import uuid
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import AsyncSessionLocal
from api.models import Comment, Like, User
from api.sentiment import analyze_mood

MAX_CONTENT_LENGTH = 200
VIRTUAL_WIDTH = 1920
VIRTUAL_HEIGHT = 1080


class CommentError(Exception):
    """评论领域错误，message 直接作为 ack.error 返回。"""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def clamp_coordinate(x: float, y: float) -> tuple[float, float]:
    """把虚拟坐标钳制在 [0,1920] x [0,1080] 内（SC-08-3）。"""
    return (
        min(VIRTUAL_WIDTH, max(0.0, float(x))),
        min(VIRTUAL_HEIGHT, max(0.0, float(y))),
    )


def validate_content(content: str) -> str:
    text = (content or "").strip()
    if not text:
        raise CommentError("评论内容不能为空")
    if len(text) > MAX_CONTENT_LENGTH:
        raise CommentError(f"评论内容不能超过 {MAX_CONTENT_LENGTH} 字")
    return text


def comment_to_dict(comment: Comment, like_count: int, liked_by_me: bool) -> dict:
    """序列化为事件契约中的 Comment 结构。"""
    return {
        "id": comment.id,
        "authorId": comment.author_id,
        "content": comment.content,
        "x": comment.x,
        "y": comment.y,
        "mood": comment.mood,
        "likeCount": like_count,
        "likedByMe": liked_by_me,
        "createdAt": comment.created_at,
        "updatedAt": comment.updated_at,
    }


async def _like_count(db: AsyncSession, comment_id: str) -> int:
    result = await db.execute(
        select(func.count()).select_from(Like).where(Like.comment_id == comment_id)
    )
    return int(result.scalar_one())


async def _liked_by_me(db: AsyncSession, comment_id: str, user_id: str) -> bool:
    result = await db.execute(
        select(Like).where(Like.comment_id == comment_id, Like.user_id == user_id)
    )
    return result.scalar_one_or_none() is not None


async def serialize_comment(comment: Comment, viewer_id: str, db: AsyncSession) -> dict:
    """按接收者派生 likedByMe（每个 socket 单独计算）。"""
    return comment_to_dict(
        comment,
        await _like_count(db, comment.id),
        await _liked_by_me(db, comment.id, viewer_id),
    )


async def get_all_comments(viewer_id: str) -> list[dict]:
    """全量快照：返回所有评论（阶段 3 断线重连同样复用）。"""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Comment).order_by(Comment.created_at))
        comments = result.scalars().all()
        return [await serialize_comment(c, viewer_id, db) for c in comments]


async def create_comment(user_id: str, content: str, x: float, y: float) -> dict:
    text = validate_content(content)
    cx, cy = clamp_coordinate(x, y)
    now = int(time.time())
    comment = Comment(
        id=uuid.uuid4().hex,
        author_id=user_id,
        content=text,
        x=cx,
        y=cy,
        mood=analyze_mood(text),
        created_at=now,
        updated_at=now,
    )
    async with AsyncSessionLocal() as db:
        db.add(comment)
        await db.commit()
        await db.refresh(comment)
        return comment_to_dict(comment, 0, False)


async def _get_owned_comment(db: AsyncSession, comment_id: str, user_id: str) -> Comment:
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    comment = result.scalar_one_or_none()
    if comment is None:
        raise CommentError("贴纸不存在")
    if comment.author_id != user_id:
        # SC-07-2 / SC-08-2 / SC-11-1：服务端强制作者校验
        raise CommentError("只能编辑自己的卡片")
    return comment


async def update_comment(user_id: str, comment_id: str, content: str) -> dict:
    text = validate_content(content)
    async with AsyncSessionLocal() as db:
        comment = await _get_owned_comment(db, comment_id, user_id)
        comment.content = text
        comment.mood = analyze_mood(text)
        comment.updated_at = int(time.time())
        await db.commit()
        await db.refresh(comment)
        return await serialize_comment(comment, user_id, db)


async def move_comment(user_id: str, comment_id: str, x: float, y: float) -> dict:
    cx, cy = clamp_coordinate(x, y)
    async with AsyncSessionLocal() as db:
        comment = await _get_owned_comment(db, comment_id, user_id)
        comment.x = cx
        comment.y = cy
        comment.updated_at = int(time.time())
        await db.commit()
        await db.refresh(comment)
        return {"id": comment.id, "x": cx, "y": cy}


async def like_comment(user_id: str, comment_id: str, liked: bool) -> dict:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Comment).where(Comment.id == comment_id))
        comment = result.scalar_one_or_none()
        if comment is None:
            raise CommentError("贴纸不存在")
        # SC-09-2：不可给自己的卡片点赞
        if comment.author_id == user_id:
            raise CommentError("不能给自己的卡片点赞")

        existing = await db.execute(
            select(Like).where(Like.comment_id == comment_id, Like.user_id == user_id)
        )
        like = existing.scalar_one_or_none()
        if liked and like is None:
            db.add(
                Like(
                    comment_id=comment_id,
                    user_id=user_id,
                    created_at=int(time.time()),
                )
            )
        elif not liked and like is not None:
            await db.delete(like)
        await db.commit()

        return {
            "id": comment_id,
            "likeCount": await _like_count(db, comment_id),
        }


async def get_users_by_ids(user_ids: list[str]) -> list[dict]:
    """在线用户资料补全（阶段 3 presence 使用）。"""
    if not user_ids:
        return []
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.id.in_(user_ids)))
        return [
            {
                "id": u.id,
                "username": u.username,
                "nickname": u.nickname,
                "color": u.color,
            }
            for u in result.scalars().all()
        ]


async def liked_state_for(comment_id: str, viewer_id: str) -> dict:
    """为单个接收者生成 comment:liked 载荷（likedByMe 按接收者派生）。"""
    async with AsyncSessionLocal() as db:
        return {
            "id": comment_id,
            "likeCount": await _like_count(db, comment_id),
            "likedByMe": await _liked_by_me(db, comment_id, viewer_id),
        }
