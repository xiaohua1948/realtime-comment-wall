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


def test_fig_prototype_real_comments() -> None:
    """需求原型里的 6 条真实职场评论：长文本情绪词覆盖与判定（曾错 4 条）。"""
    assert analyze_mood(
        "点赞这次新上的财务审批系统！以前报销流程真是职场折磨，现在手机上一键提交，"
        "进度透明化，平均打款时间缩短了一半。建议全公司推广。"
    ) == "positive"
    assert analyze_mood(
        "部门最近出现了很严重的资源加班风气，领导不走没人敢走。这种靠时长来衡量产出"
        "的逻辑很过时，不仅消耗了大家的耐心，更降低了真正的核心效率。"
    ) == "negative"
    assert analyze_mood(
        "目前业务侧和技术侧的沟通成本极高。每次遇到边界模糊的问题，第一反应不是如何"
        "解决，而是先自证清白。如果KPI里不加协作维度的考评，项目推进只会越来越难。"
    ) == "negative"
    assert analyze_mood(
        "感谢公司在休息区增设的静音舱。这对我们开放办公区太及时了。偶尔打个电话或者"
        "开个小组会议都能有个独立的小空间，极大地提升了幸福感。"
    ) == "positive"
    assert analyze_mood(
        "最近公司规模扩大，工位安排得非常密集，但希望能持续优化一下通风系统。目前"
        "夏天下午二氧化碳浓度读数很高，容易导致员工犯困。"
    ) == "negative"
    assert analyze_mood(
        "很多老员工反馈，新人同事的薪酬倒挂现象比较明显。如果公司没有一个薪酬对齐机制"
        "来对标市场水平，很难留住核心骨干。"
    ) == "negative"


def test_contrast_and_time_comparison() -> None:
    """转折与"之前…现在"对比：以转折/现状后的情绪为准。"""
    assert analyze_mood("界面不错，但是经常卡顿") == "negative"
    assert analyze_mood("之前很难用，现在顺多了") == "positive"
    # "不但"中的"但"不是转折词，不应翻转判定
    assert analyze_mood("这个问题不但没解决，反而更糟") == "negative"
    assert analyze_mood("不仅效率高，而且很稳定") == "positive"


def test_word_table_covers_workplace_vocabulary() -> None:
    """原词表只有短词，长评论里的职场情绪词一个都没命中导致误判为中性。"""
    assert analyze_mood("太卡了，根本没法用") == "negative"
    assert analyze_mood("经常出问题，很失望") == "negative"
    assert analyze_mood("这个需求下周上线") == "neutral"
