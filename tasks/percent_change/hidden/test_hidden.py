import pytest

from money import percent_change


def test_decrease():
    assert percent_change(200, 150) == -25.0


def test_negative_base():
    assert percent_change(-50, -25) == 50.0


def test_zero_base():
    with pytest.raises(ValueError):
        percent_change(0, 10)
