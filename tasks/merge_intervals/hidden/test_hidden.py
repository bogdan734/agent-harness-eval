from intervals import merge


def test_touching():
    assert merge([(1, 2), (2, 3)]) == [(1, 3)]


def test_contained():
    assert merge([(1, 10), (2, 3)]) == [(1, 10)]


def test_disjoint():
    assert merge([(3, 4), (1, 2)]) == [(1, 2), (3, 4)]


def test_empty():
    assert merge([]) == []
