import pytest
from scipy.stats import binomtest

from harness.stats import mcnemar, wilson


def test_wilson_matches_the_textbook_example():
    low, high = wilson(8, 20)
    assert (round(low, 3), round(high, 3)) == (0.219, 0.613)


def test_wilson_stays_inside_zero_and_one():
    assert wilson(0, 20)[0] == 0.0
    assert wilson(20, 20)[1] == 1.0


@pytest.mark.parametrize(("a", "b"), [(0, 0), (1, 5), (7, 2), (10, 10), (0, 9)])
def test_mcnemar_matches_scipy(a, b):
    expected = 1.0 if a + b == 0 else binomtest(a, a + b, 0.5).pvalue
    assert mcnemar(a, b) == pytest.approx(expected)


def test_pass_rate_figure_writes_a_png(tmp_path):
    from harness.experiments import MODELS, VARIANTS
    from harness.plot import figure

    summary = {m: {v: {"rate": 0.5, "ci": (0.3, 0.7)} for v in VARIANTS} for m in MODELS}
    out = tmp_path / "p.png"
    figure(summary, out)
    assert out.read_bytes()[:4] == b"\x89PNG"
