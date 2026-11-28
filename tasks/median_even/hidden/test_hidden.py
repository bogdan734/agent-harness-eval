from stats import median


def test_even_length():
    assert median([4, 1, 3, 2]) == 2.5


def test_odd_length():
    assert median([5, 1, 3]) == 3


def test_single():
    assert median([7]) == 7


def test_does_not_mutate():
    data = [3, 1, 2]
    median(data)
    assert data == [3, 1, 2]
