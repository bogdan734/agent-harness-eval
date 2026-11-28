from dedupe import dedupe


def test_order_numbers():
    assert dedupe([3, 1, 3, 2, 1]) == [3, 1, 2]


def test_empty():
    assert dedupe([]) == []


def test_no_duplicates_unchanged():
    assert dedupe(["z", "y", "x"]) == ["z", "y", "x"]
