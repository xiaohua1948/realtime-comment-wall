from api.sentiment import analyze_mood


def test_negative_sentence() -> None:
    # 对应 SC-15-1 负面示例
    assert analyze_mood("流程太繁琐，效率很低") == "negative"


def test_positive_sentence() -> None:
    # 对应 SC-15-1 正面示例
    assert analyze_mood("协作很顺畅，建议很好") == "positive"


def test_neutral_sentence() -> None:
    assert analyze_mood("今天的会议在三点开始") == "neutral"


def test_negation_flips_polarity() -> None:
    assert analyze_mood("这个功能很好") == "positive"
    assert analyze_mood("这个功能不好") == "negative"


def test_empty_text_is_neutral() -> None:
    assert analyze_mood("") == "neutral"


def test_sc151_three_categories() -> None:
    """SC-15-1：明显负面 / 正面 / 中性陈述三类分类正确。"""
    assert analyze_mood("界面经常卡顿，体验很差") == "negative"
    assert analyze_mood("团队协作顺畅，建议很实用") == "positive"
    assert analyze_mood("需求文档已更新到第三版") == "neutral"


def test_sc152_reclassify_after_edit() -> None:
    """SC-15-2：同一条内容由中性改为强烈负面后情绪改变。"""
    original = "这个方案还需要讨论"
    edited = "这个方案太糟糕了，效率很低，非常失望"
    assert analyze_mood(original) == "neutral"
    assert analyze_mood(edited) == "negative"


def test_degree_adverb_amplifies() -> None:
    assert analyze_mood("好") == "positive"
    assert analyze_mood("非常好") == "positive"
