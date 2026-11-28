from rotate import rotate


def test_basic():
    assert rotate([1, 2, 3, 4], 1) == [4, 1, 2, 3]


def test_zero_and_full_turn():
    assert rotate([1, 2, 3], 0) == [1, 2, 3]
    assert rotate([1, 2, 3], 3) == [1, 2, 3]


def test_empty():
    assert rotate([], 5) == []


def test_wraps_more_than_one_turn():
    assert rotate([1, 2, 3, 4], 6) == [3, 4, 1, 2]


def test_negative_rotates_left():
    assert rotate([1, 2, 3], -1) == [2, 3, 1]
