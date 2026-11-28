from search import index_of


def test_finds_last():
    assert index_of([1, 3, 5, 7], 7) == 3
