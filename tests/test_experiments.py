from harness.experiments import summary


def _row(variant, task, passed):
    return {"model": "qwen2.5-coder:7b", "variant": variant, "task": task, "passed": passed}


def test_summary_pairs_only_tasks_both_variants_finished():
    rows = [
        _row("agent", "a", True),
        _row("agent", "b", False),
        _row("agent", "c", True),
        _row("agent + tests", "a", False),
        _row("agent + tests", "b", True),
    ]
    paired = summary(rows)["qwen2.5-coder:7b"]["agent vs agent + tests"]
    assert (paired["only_first"], paired["only_second"]) == (1, 1)
