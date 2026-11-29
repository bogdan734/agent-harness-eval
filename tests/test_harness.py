import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from harness.agent import MAX_STEPS, agent, one_shot, parse_call
from harness.tasks import grade, load_tasks, prepare

TASKS = load_tasks()


def _by_name(name):
    return next(t for t in TASKS if t.name == name)


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.name)
def test_every_task_is_broken_and_its_solution_passes(task, tmp_path):
    prepare(task, tmp_path)
    visible = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_visible.py"],
        cwd=tmp_path,
        capture_output=True,
        check=False,
    )
    assert visible.returncode != 0, "the buggy module must fail its visible test"
    assert not grade(task, tmp_path)
    shutil.copy(task.root / "solution.py", tmp_path / task.module)
    assert grade(task, tmp_path)


def test_the_workspace_never_contains_hidden_tests_or_the_solution(tmp_path):
    task = TASKS[0]
    prepare(task, tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(["issue.md", task.module, "test_visible.py"])


def _scripted(replies):
    """A fake model that answers with the given messages in order and records what it was sent."""
    sent = []

    def chat(messages):
        sent.append([dict(m) for m in messages])
        return replies[len(sent) - 1]

    chat.sent = sent
    return chat


def _call(name, **arguments):
    return json.dumps({"name": name, "arguments": arguments})


def test_the_agent_loop_runs_tools_and_stops_on_finish(tmp_path):
    task = _by_name("median_even")
    prepare(task, tmp_path)
    fix = (task.root / "solution.py").read_text()
    chat = _scripted(
        [
            _call("read_file", path="stats.py"),
            _call("write_file", path="stats.py", content=fix),
            _call("run_tests"),
            _call("finish"),
        ]
    )
    attempt = agent(chat, task, tmp_path, with_tests=True)
    assert (attempt.finished, attempt.steps, attempt.bad_calls) == (True, 4, 0)
    assert "def median" in chat.sent[1][-1]["content"]  # the file came back as a tool result
    assert chat.sent[3][-1]["content"].startswith("Result:\nPASSED")
    assert grade(task, tmp_path)
    # one line per tool call: the tool, its file and the start of the result
    assert [line.split(":")[0] for line in attempt.log] == ["read_file stats.py", "write_file stats.py", "run_tests"]
    assert attempt.log[2].startswith("run_tests: PASSED")


def test_paths_outside_the_project_are_refused(tmp_path):
    task = _by_name("median_even")
    prepare(task, tmp_path)
    chat = _scripted([_call("read_file", path="../../etc/passwd"), _call("finish")])
    attempt = agent(chat, task, tmp_path, with_tests=False)
    assert attempt.bad_calls == 1
    assert chat.sent[1][-1]["content"].startswith("Result:\nerror:")


def test_run_tests_is_unavailable_without_test_feedback(tmp_path):
    task = _by_name("median_even")
    prepare(task, tmp_path)
    chat = _scripted([_call("run_tests"), _call("finish")])
    assert agent(chat, task, tmp_path, with_tests=False).bad_calls == 1


def test_the_loop_gives_up_after_max_steps(tmp_path):
    task = _by_name("median_even")
    prepare(task, tmp_path)
    chat = _scripted([_call("read_file", path="stats.py")] * MAX_STEPS)
    attempt = agent(chat, task, tmp_path, with_tests=False)
    assert (attempt.finished, attempt.reason, attempt.steps) == (False, "max_steps", MAX_STEPS)


def test_one_shot_writes_the_returned_file(tmp_path):
    task = _by_name("leap_century")
    prepare(task, tmp_path)
    fix = (task.root / "solution.py").read_text()
    chat = _scripted([f"Here:\n```python\n{fix}```"])
    assert one_shot(chat, task, tmp_path).finished
    assert grade(task, Path(tmp_path))


def test_parse_call_finds_json_inside_prose_and_fences():
    assert parse_call('Sure.\n```json\n{"name": "read_file", "arguments": {"path": "a.py"}}\n```') == (
        "read_file",
        {"path": "a.py"},
    )
    assert parse_call("no call here {not json}") is None


def test_an_unparseable_reply_is_counted_and_the_model_is_told(tmp_path):
    task = _by_name("median_even")
    prepare(task, tmp_path)
    chat = _scripted(["I think the bug is in median.", _call("finish")])
    attempt = agent(chat, task, tmp_path, with_tests=False)
    assert (attempt.bad_calls, attempt.finished) == (1, True)
    assert chat.sent[1][-1]["content"].startswith("Result:\nerror:")


def test_edit_file_replaces_a_unique_snippet(tmp_path):
    task = _by_name("leap_century")
    prepare(task, tmp_path)
    chat = _scripted(
        [
            _call(
                "edit_file",
                path="calendar_rules.py",
                old="return year % 4 == 0",
                new="return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)",
            ),
            _call("finish"),
        ]
    )
    assert agent(chat, task, tmp_path, with_tests=False).bad_calls == 0
    assert grade(task, tmp_path)


def test_tool_examples_name_the_file_of_the_task(tmp_path):
    task = _by_name("leap_century")
    prepare(task, tmp_path)
    chat = _scripted(["no call", _call("finish")])
    agent(chat, task, tmp_path, with_tests=True)
    system, error = chat.sent[0][0]["content"], chat.sent[1][-1]["content"]
    assert system.count('{"path": "calendar_rules.py"') == 3
    assert "stats.py" not in system and '"calendar_rules.py"' in error and "x.py" not in error


def test_an_edit_that_changes_nothing_is_an_error(tmp_path):
    task = _by_name("leap_century")
    prepare(task, tmp_path)
    same = "return year % 4 == 0"
    chat = _scripted([_call("edit_file", path="calendar_rules.py", old=same, new=same), _call("finish")])
    assert agent(chat, task, tmp_path, with_tests=False).bad_calls == 1
    assert chat.sent[1][-1]["content"] == "Result:\nerror: old and new are the same, the file would not change"


def test_agent_with_the_file_starts_from_its_source_and_the_visible_test(tmp_path):
    task = _by_name("leap_century")
    prepare(task, tmp_path)
    source, test = (tmp_path / task.module).read_text(), (tmp_path / "test_visible.py").read_text()
    with_file, plain = _scripted([_call("finish")]), _scripted([_call("finish")])
    agent(with_file, task, tmp_path, with_tests=False, with_file=True)
    agent(plain, task, tmp_path, with_tests=False)
    assert source in with_file.sent[0][1]["content"] and test in with_file.sent[0][1]["content"]
    assert source not in plain.sent[0][1]["content"]
    assert with_file.sent[0][0] == plain.sent[0][0]  # same tools, same rules
