from harness.experiments import attempt, summary
from harness.tasks import load_tasks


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


def test_an_attempt_row_keeps_the_tool_log(monkeypatch):
    task = next(t for t in load_tasks() if t.name == "median_even")
    replies = iter(['{"name": "read_file", "arguments": {"path": "stats.py"}}', '{"name": "finish", "arguments": {}}'])
    monkeypatch.setattr("harness.experiments.ollama", lambda model: lambda messages: next(replies))
    row = attempt("any model", "agent", task)
    assert (row["passed"], row["steps"], row["reason"]) == (False, 2, "finished")
    assert len(row["log"]) == 1 and row["log"][0].startswith("read_file stats.py: def median")


def test_summary_compares_the_loop_with_the_file_against_both_neighbours():
    rows = [_row(v, "a", v != "agent") for v in ("one-shot", "agent", "agent + tests", "agent + file")]
    out = summary(rows)["qwen2.5-coder:7b"]
    assert out["agent vs agent + file"] == {"only_first": 0, "only_second": 1, "p": 1.0}
    assert out["one-shot vs agent + file"]["only_first"] == 0
