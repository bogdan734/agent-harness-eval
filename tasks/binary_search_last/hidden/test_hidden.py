from search import index_of


def test_every_position():
    items = [2, 4, 6, 8, 10, 12]
    assert [index_of(items, x) for x in items] == list(range(6))


def test_missing():
    assert index_of([2, 4, 6], 5) == -1


def test_single_and_empty():
    assert index_of([9], 9) == 0
    assert index_of([], 1) == -1
