"""智能整理：按情绪分组计算统一网格布局（SC-17-1、SC-17-2）。

服务端计算坐标并持久化，所有客户端通过 wall:reorganized 接收一致结果。
布局：三列（正面/中性/负面），每列内垂直等距排列，整体在 1920x1080 内居中。
"""

from __future__ import annotations

from sqlalchemy import select

from api.database import AsyncSessionLocal
from api.models import Comment

VIRTUAL_WIDTH = 1920
VIRTUAL_HEIGHT = 1080

MOOD_ORDER = ("positive", "neutral", "negative")
COLUMN_CENTERS = (VIRTUAL_WIDTH * 0.25, VIRTUAL_WIDTH * 0.5, VIRTUAL_WIDTH * 0.75)
CARD_WIDTH = 220
CARD_HEIGHT = 132
GAP_Y = 24
TOP_MARGIN = 140


def compute_layout(items: list[dict]) -> dict[str, tuple[float, float]]:
    """按情绪分组计算坐标。items 为 [{id, mood}]，返回 {id: (x, y)}。"""
    groups: dict[str, list[str]] = {mood: [] for mood in MOOD_ORDER}
    for item in items:
        mood = item.get("mood")
        if mood in groups:
            groups[mood].append(item["id"])

    result: dict[str, tuple[float, float]] = {}
    # 最后一张卡片底边不得越出画布，否则触发数据契约 CHECK(y <= 1080) 约束
    max_bottom = VIRTUAL_HEIGHT - CARD_HEIGHT
    for col_idx, mood in enumerate(MOOD_ORDER):
        ids = groups[mood]
        center_x = COLUMN_CENTERS[col_idx]
        x = center_x - CARD_WIDTH / 2
        n = len(ids)
        if n == 0:
            continue
        # 行距自适应：贴纸多时压缩间距，保证整列都落在画布内（大墙也能整理）
        ideal_step = CARD_HEIGHT + GAP_Y
        step = min(ideal_step, (max_bottom - TOP_MARGIN) / (n - 1)) if n > 1 else 0.0
        block_height = (n - 1) * step + CARD_HEIGHT
        start_y = max(TOP_MARGIN, (VIRTUAL_HEIGHT - block_height) / 2)
        for row, cid in enumerate(ids):
            y = start_y + row * step
            result[cid] = (float(x), float(y))
    return result


async def compute_organized_layout() -> list[dict]:
    """只计算按情绪聚类的坐标并广播，**不持久化**。

    智能整理是临时视图：客户端应用新坐标展示，但数据库保留用户的原始布局，
    下次打开（重新拉 wall:state 快照）自然恢复原样。
    """
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Comment))
        comments = result.scalars().all()
        items = [{"id": c.id, "mood": c.mood} for c in comments]
        layout = compute_layout(items)
        return [
            {"id": cid, "x": xy[0], "y": xy[1]}
            for cid, xy in layout.items()
        ]


async def organize_all() -> list[dict]:
    """兼容旧调用：计算布局并持久化坐标。现网 organize:auto 已改用只读预览。"""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Comment))
        comments = result.scalars().all()
        items = [{"id": c.id, "mood": c.mood} for c in comments]
        layout = compute_layout(items)
        for comment in comments:
            if comment.id in layout:
                x, y = layout[comment.id]
                comment.x = x
                comment.y = y
        await db.commit()
        return [
            {"id": cid, "x": xy[0], "y": xy[1]}
            for cid, xy in layout.items()
        ]
