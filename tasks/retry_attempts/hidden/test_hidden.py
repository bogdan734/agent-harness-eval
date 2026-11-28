import pytest

from retry import retry


def test_raises_the_last_error():
    calls = []

    @retry(times=2)
    def always():
        calls.append(1)
        raise KeyError(len(calls))

    with pytest.raises(KeyError):
        always()
    assert len(calls) == 2


def test_success_first_time():
    calls = []

    @retry(times=5)
    def fine():
        calls.append(1)
        return 7

    assert fine() == 7 and len(calls) == 1


def test_keeps_the_name():
    @retry(times=1)
    def named():
        return 1

    assert named.__name__ == "named"
