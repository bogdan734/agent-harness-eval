import pytest

from window import moving_average


def test_window_equals_length():
    assert moving_average([2, 4, 6], 3) == [4.0]


def test_window_one():
    assert moving_average([1, 2], 1) == [1.0, 2.0]


def test_window_too_large():
    assert moving_average([1, 2], 3) == []


def test_rejects_zero():
    with pytest.raises(ValueError):
        moving_average([1], 0)
