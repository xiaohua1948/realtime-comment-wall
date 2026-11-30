"""轻量中文情绪分类：jieba 分词 + 情感词典 + 否定/程度/转折规则。

输出 positive / neutral / negative。设计为纯函数，零外部模型依赖，
便于扩展词库；在评论发布与编辑时由 comments.py 调用，贴纸即时着色。
"""

from __future__ import annotations

import re

import jieba

# 情感词 -> 强度权重（强情绪词权重更高，避免长评论被中性词稀释）
POSITIVE_WORDS: dict[str, float] = {
    # 通用正向
    "好": 1.0, "不错": 1.2, "很好": 1.4, "棒": 1.5, "赞": 1.5, "点赞": 1.4,
    "优秀": 1.5, "出色": 1.5, "惊艳": 1.8, "给力": 1.5, "完美": 1.8,
    "满意": 1.4, "喜欢": 1.3, "开心": 1.4, "惊喜": 1.4, "幸福感": 1.6,
    "感谢": 1.3, "谢谢": 1.2, "支持": 1.2, "推荐": 1.3,
    # 体验正向
    "顺畅": 1.4, "流畅": 1.4, "高效": 1.4, "方便": 1.3, "便捷": 1.3,
    "稳定": 1.3, "清晰": 1.2, "友好": 1.2, "贴心": 1.4, "周到": 1.4,
    "可靠": 1.3, "及时": 1.2, "实用": 1.3, "美观": 1.2, "漂亮": 1.2,
    "简洁": 1.2, "舒服": 1.3, "美观": 1.2, "优化": 1.0, "改善": 1.2,
    "提升": 1.2, "进步": 1.2, "亮点": 1.3, "突破": 1.4, "领先": 1.4,
    "透明化": 1.2, "缩短": 1.1, "增长": 1.1, "解决": 1.0, "降本": 1.1,
    "增效": 1.1, "减负": 1.2, "推广": 0.8, "福利": 1.2, "灵活": 1.1,
    "合理": 1.2, "公平": 1.3, "尊重": 1.4, "温暖": 1.3,
    "顺": 1.2, "顺多": 1.3, "好转": 1.4, "改善": 1.2, "解决": 1.0,
}

NEGATIVE_WORDS: dict[str, float] = {
    # 通用负向
    "差": -1.3, "糟糕": -1.8, "很差": -1.6, "不好": -1.3, "不行": -1.3,
    "不好用": -1.6, "不怎么样": -1.5, "不满意": -1.6, "不喜欢": -1.4,
    "失望": -1.6, "不满": -1.5, "讨厌": -1.5, "烦躁": -1.4, "崩溃": -1.8,
    "浪费": -1.4, "鸡肋": -1.5, "退步": -1.4, "缺陷": -1.4, "瑕疵": -1.3,
    "漏洞": -1.5, "故障": -1.5, "没用": -1.5, "鸡肋": -1.5,
    # 体验负向
    "繁琐": -1.4, "复杂": -1.1, "低效": -1.4, "慢": -1.2, "缓慢": -1.3,
    "卡": -1.2, "卡顿": -1.5, "难用": -1.6, "不便": -1.3, "迟钝": -1.3,
    "模糊": -1.1, "死机": -1.7, "问题": -1.1, "bug": -1.4, "错误": -1.3,
    "失败": -1.5, "堵塞": -1.3, "拥堵": -1.3, "混乱": -1.4, "粗糙": -1.3,
    "麻烦": -1.3, "重复": -1.1, "延迟": -1.2, "打断": -1.2, "踢出": -1.3,
    # 职场语境负向（需求图真实评论）
    "折磨": -1.8, "加班": -1.3, "过劳": -1.7, "内卷": -1.5, "倒挂": -1.6,
    "过时": -1.4, "消耗": -1.4, "密集": -1.0, "犯困": -1.2, "自证清白": -1.5,
    "边界模糊": -1.3, "成本高": -1.3, "留不住": -1.5, "难留": -1.5,
    "严重": -1.2, "风险": -1.2, "隐患": -1.4, "压力": -1.1, "抱怨": -1.4,
    "糟": -1.4, "更糟": -1.6, "反而更糟": -1.8, "恶化": -1.6, "倒退": -1.4,
}

NEGATORS = {"不", "没", "无", "别", "非", "未", "莫", "勿"}
# 这些"不X"是固定搭配或关联词，不应触发反转
NEGATION_EXCEPTIONS = {"不仅", "不但", "不管", "不过", "不止", "不论", "不单"}
DEGREE_WORDS = {
    "很": 1.5, "非常": 2.0, "特别": 2.0, "太": 1.8, "超": 1.8,
    "极": 2.0, "十分": 1.8, "相当": 1.5, "格外": 1.5, "尤其": 1.5,
    "比较": 0.8, "有点": 0.7, "稍微": 0.7, "非常": 2.0,
}
# 转折词：其后内容权重更高（中文表达习惯：转折后才是真实态度）
CONTRAST_WORDS = {"但", "但是", "不过", "然而", "可惜", "遗憾", "只是", "问题是"}

# 预编译：按长度降序的词表，用于原文最长匹配（兜住 jieba 切不出的复合词）
_ALL_WORDS = sorted(
    [(w, s) for w, s in {**POSITIVE_WORDS, **NEGATIVE_WORDS}.items()],
    key=lambda p: len(p[0]), reverse=True,
)
_WORD_RE = re.compile("|".join(re.escape(w) for w, _ in _ALL_WORDS)) if _ALL_WORDS else None


def _word_weight(word: str) -> float:
    if word in POSITIVE_WORDS:
        return POSITIVE_WORDS[word]
    if word in NEGATIVE_WORDS:
        return NEGATIVE_WORDS[word]
    return 0.0


def analyze_mood(text: str) -> str:
    """根据文本内容返回 positive / neutral / negative。"""
    text = (text or "").strip()
    if not text:
        return "neutral"

    score = 0.0
    hits = 0

    # 1) 用 jieba 分词逐个判定（含否定/程度规则）
    words = [w.strip() for w in jieba.cut(text) if w.strip()]
    for i, word in enumerate(words):
        base = _word_weight(word)
        if base == 0.0:
            continue
        factor = 1.0
        for prev in words[max(0, i - 2):i]:
            if prev in DEGREE_WORDS:
                factor *= DEGREE_WORDS[prev]
            if prev in NEGATORS and prev not in NEGATION_EXCEPTIONS:
                factor *= -1
        score += base * factor
        hits += 1

    # 2) 原文最长匹配兜底：捕获未被 jieba 单独切出的情绪词（如"加班""倒挂""透明化"）
    matched = _WORD_RE.findall(text) if _WORD_RE else []
    jieba_hits = {w for w in words if _word_weight(w) != 0.0}
    for w in matched:
        if w not in jieba_hits:
            score += _word_weight(w)
            hits += 1

    # 3) 转折/时间对比加权：转折或"之前…现在…"之后的情绪更代表当前真实态度
    #    用正则排除"不但/不仅"中的"但"被误判为转折
    contrast_pattern = re.compile(
        r"(?<![不])但|但是|不过|然而|可惜|遗憾|只是|问题是|现在|如今|目前|现在"
    )
    matches = list(contrast_pattern.finditer(text))
    if matches:
        tail = text[matches[-1].end():]  # 取最靠后标记之后的片段
        tail_score = 0.0
        for w in (_WORD_RE.findall(tail) if _WORD_RE else []):
            tail_score += _word_weight(w)
        if tail_score != 0.0:
            # 用转折/现状的情绪主导整体判定（放大其权重）
            score = score * 0.4 + tail_score * 1.6

    # 4) 阈值判定：净分为主；命中多但净分小的长文本用轻微倾向兜底
    if score >= 0.8:
        return "positive"
    if score <= -0.8:
        return "negative"
    if score > 0 and hits >= 2:
        return "positive"
    if score < 0 and hits >= 2:
        return "negative"
    return "neutral"
