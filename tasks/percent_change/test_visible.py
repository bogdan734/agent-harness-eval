from money import percent_change


def test_returns_percent():
    assert percent_change(50, 75) == 50.0
