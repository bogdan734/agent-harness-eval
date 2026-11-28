from clamp import clamp


def test_above_and_below():
    assert clamp(15, 0, 10) == 10
    assert clamp(-5, 0, 10) == 0
