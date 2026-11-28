import pytest

from duration import parse_duration


def test_minutes_and_seconds():
    assert parse_duration("2m5s") == 125


def test_hours():
    assert parse_duration("3h") == 10800


def test_all_units():
    assert parse_duration("1h1m1s") == 3661


def test_rejects_garbage():
    with pytest.raises(ValueError):
        parse_duration("ten minutes")
