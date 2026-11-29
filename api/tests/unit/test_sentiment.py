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
