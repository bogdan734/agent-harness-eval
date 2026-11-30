from harness.failures import edits_unread, outcome, repeats, table


def test_outcome_names_the_tool_or_the_reason_a_call_failed():
    assert outcome("read_file cache.py: from collections import OrderedDict") == "read_file"
    assert outcome("edit_file cache.py: edited cache.py") == "edit_file"
    assert outcome("run_tests: FAILED\n1 failed") == "run_tests failed"
    assert outcome("run_tests: PASSED\n1 passed") == "run_tests passed"
    assert outcome("?: error: reply with one JSON tool call") == "not a tool call"
    zero = "edit_file cache.py: error: the old text occurs 0 times in cache.py, it must occur exactly once"
    assert outcome(zero) == "old text not in the file"
    assert outcome(zero.replace("0 times", "2 times")) == "old text not unique"
    assert (
        outcome("edit_file a.py: error: old and new are the same, the file would not change") == "edit changes nothing"
    )
    assert outcome("read_file b.py: error: b.py does not exist") == "other error"


def test_edits_unread_is_true_when_the_first_change_comes_before_the_module_is_read():
    read, edit = "read_file cache.py: class LRU", "edit_file cache.py: edited cache.py"
    failed_edit = "edit_file cache.py: error: the old text occurs 0 times in cache.py, it must occur exactly once"
    assert edits_unread([failed_edit, read, edit])
    assert edits_unread(["read_file test_visible.py: from cache import LRU", edit])  # the test is not the module
    assert not edits_unread([read, edit])
    assert not edits_unread([read])  # nothing was changed at all


def test_repeats_finds_the_same_call_with_the_same_result_three_times_in_a_row():
    assert repeats(["a: x", "b: y", "b: y", "b: y"])
    assert not repeats(["b: y", "b: y", "a: x", "b: y"])


def test_table_leaves_reading_blank_when_the_prompt_holds_the_file():
    row = {"model": "m", "variant": "agent + file", "task": "t", "reason": "finished", "passed": False}
    cells = table([row | {"log": ["edit_file m.py: edited m.py"]}]).splitlines()[-1].split(" | ")
    assert cells[5] == "—"


def test_table_counts_calls_and_behaviours_per_model_and_variant():
    failed_edit = "edit_file m.py: error: the old text occurs 0 times in m.py, it must occur exactly once"
    row = {"model": "m", "variant": "agent + tests", "task": "t", "reason": "finished"}
    rows = [
        row
        | {
            "passed": True,
            "log": ["read_file m.py: def f", "edit_file m.py: edited m.py", "run_tests: PASSED\n1 passed"],
        },
        row | {"passed": False, "log": [failed_edit, failed_edit, failed_edit, "run_tests: PASSED\n1 passed"]},
        {"model": "m", "variant": "one-shot", "task": "t", "reason": "answered", "passed": True, "log": []},
    ]
    lines = table(rows).splitlines()
    assert len(lines) == 3  # header, separator and one line: one-shot attempts make no tool calls
    assert lines[2] == "| m | agent + tests | 7 | 43% | 43% | 1 of 2 | 1 of 2 | 2 | 1 |"
