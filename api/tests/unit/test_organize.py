from api.organize import COLUMN_CENTERS, compute_layout


def test_grouped_by_mood_into_columns() -> None:
    items = [
        {"id": "p1", "mood": "positive"},
        {"id": "n1", "mood": "neutral"},
        {"id": "g1", "mood": "negative"},
    ]
    layout = compute_layout(items)
    # 三类各占一列的中心 x
    assert layout["p1"][0] == COLUMN_CENTERS[0] - 110
    assert layout["n1"][0] == COLUMN_CENTERS[1] - 110
    assert layout["g1"][0] == COLUMN_CENTERS[2] - 110


def test_same_mood_stacked_vertically() -> None:
    items = [
        {"id": "p1", "mood": "positive"},
        {"id": "p2", "mood": "positive"},
    ]
    layout = compute_layout(items)
    assert layout["p1"][0] == layout["p2"][0]  # 同列 x 相同
    assert layout["p2"][1] > layout["p1"][1]  # 第二行 y 更大


def test_coordinates_inside_canvas() -> None:
    items = [
        {"id": f"p{i}", "mood": "positive"} for i in range(5)
    ] + [
        {"id": f"g{i}", "mood": "negative"} for i in range(5)
    ]
    layout = compute_layout(items)
    for x, y in layout.values():
        assert 0 <= x <= 1920
        assert 0 <= y <= 1080


def test_empty_input() -> None:
    assert compute_layout([]) == {}
