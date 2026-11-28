import calendar

from calendar_rules import is_leap


def test_matches_the_standard_library():
    assert all(is_leap(y) == calendar.isleap(y) for y in range(1580, 2500))
