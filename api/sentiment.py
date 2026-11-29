"""轻量中文情绪分类：jieba 分词 + 情感词典 + 否定/程度副词规则。

输出 positive / neutral / negative。设计为纯函数，便于阶段 4 扩展词库或替换模型。
"""

from __future__ import annotations

import jieba

POSITIVE_WORDS = {
    "好", "不错", "很好", "棒", "赞", "优秀", "顺畅", "高效", "方便", "满意",
    "喜欢", "清晰", "友好", "快", "稳定", "高效", "出色", "惊艳", "贴心",
    "改善", "提升", "推荐", "开心", "惊喜", "实用", "美观", "舒服", "给力",
}
NEGATIVE_WORDS = {
    "差", "糟糕", "繁琐", "复杂", "低效", "慢", "卡", "卡顿", "难用", "失望",
    "不满", "问题", "bug", "错误", "失败", "堵塞", "混乱", "粗糙", "麻烦",
    "烦躁", "讨厌", "崩溃", "重复", "浪费", "不便", "迟钝", "模糊", "死机",
    "不好", "不行", "不好用", "不怎么样", "不满意", "不喜欢", "不清晰",
}
NEGATORS = {"不", "没", "无", "别", "非", "未", "莫", "勿"}
DEGREE_WORDS = {"很": 1.5, "非常": 2.0, "特别": 2.0, "太": 1.8, "极": 2.0, "超": 1.8}


def analyze_mood(text: str) -> str:
    """根据文本内容返回 positive / neutral / negative。"""
    words = [w.strip() for w in jieba.cut(text or "") if w.strip()]
    score = 0.0

    for i, word in enumerate(words):
        base = 0.0
        if word in POSITIVE_WORDS or word.strip() in POSITIVE_WORDS:
            base = 1.0
        elif word in NEGATIVE_WORDS or word.strip() in NEGATIVE_WORDS:
            base = -1.0
        if base == 0.0:
            continue

        factor = 1.0
        # 向前看两个词，处理程度副词与否定词（如"非常不好"、"流程太繁琐"）
        for prev in words[max(0, i - 2) : i]:
            if prev in DEGREE_WORDS:
                factor *= DEGREE_WORDS[prev]
            if prev in NEGATORS:
                factor *= -1
        score += base * factor

    if score > 0.5:
        return "positive"
    if score < -0.5:
        return "negative"
    return "neutral"
