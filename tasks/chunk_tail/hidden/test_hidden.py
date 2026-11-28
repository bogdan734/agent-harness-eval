import pytest

from chunks import chunk


def test_keeps_the_tail():
    assert chunk(list(range(7)), 3) == [[0, 1, 2], [3, 4, 5], [6]]


def test_exact_multiple():
    assert chunk([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]


def test_empty():
    assert chunk([], 3) == []


def test_size_larger_than_list():
    assert chunk([1, 2], 5) == [[1, 2]]


def test_rejects_zero_size():
    with pytest.raises(ValueError):
        chunk([1], 0)
