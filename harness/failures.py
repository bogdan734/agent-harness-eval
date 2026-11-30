import argparse
import json
from collections.abc import Sequence

from harness.experiments import RESULTS

REASONS = (  # text of a tool error, and what it is called in the table
    ("occurs 0 times", "old text not in the file"),
    ("it must occur exactly once", "old text not unique"),
    ("old and new are the same", "edit changes nothing"),
)


def outcome(line: str) -> str:
    """What one line of an attempt's log records: the tool that ran, or why the call failed."""
    call, _, result = line.partition(": ")
    tool = call.split(" ")[0]
    if tool == "?":
        return "not a tool call"
    if tool == "run_tests":
        return "run_tests passed" if result.startswith("PASSED") else "run_tests failed"
    if not result.startswith("error:"):
        return tool
    return next((name for text, name in REASONS if text in result), "other error")


def edits_unread(log: list[str]) -> bool:
    """True when the first attempt to change a file comes before the module has been read."""
    for line in log:
        call = line.partition(": ")[0]
        if call.startswith(("edit_file", "write_file")):
            return True
        if call.startswith("read_file") and "test_visible.py" not in call and outcome(line) == "read_file":
            return False
    return False


def repeats(log: list[str], times: int = 3) -> bool:
    """True when the same call with the same result occurs `times` times in a row."""
    return any(len(set(log[i : i + times])) == 1 for i in range(len(log) - times + 1))


def table(rows: list[dict]) -> str:
    """Markdown table of what the agent did, per model and variant, from the tool logs."""
    header = (
        "| Model | Variant | Tool calls | Failed | Old text not in the file | Changed a file it had not read | "
        "Repeated a call 3 times | Finished after the visible test passed | of them solved |"
    )
    lines = [header, "|" + "---|" * 9]
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        if row["log"]:
            groups.setdefault((row["model"], row["variant"]), []).append(row)
    for (model, variant), attempts in groups.items():
        calls = [outcome(line) for a in attempts for line in a["log"]]
        failed = sum(
            c not in ("read_file", "edit_file", "write_file", "run_tests passed", "run_tests failed") for c in calls
        )
        after_pass = [a for a in attempts if a["reason"] == "finished" and _last_test(a["log"]) == "run_tests passed"]
        cells = [
            model,
            variant,
            str(len(calls)),
            f"{failed / len(calls):.0%}",
            f"{calls.count('old text not in the file') / len(calls):.0%}",
            # with the file in its first prompt the model has read it before any call
            "—" if variant == "agent + file" else f"{sum(edits_unread(a['log']) for a in attempts)} of {len(attempts)}",
            f"{sum(repeats(a['log']) for a in attempts)} of {len(attempts)}",
            str(len(after_pass)),
            str(sum(a["passed"] for a in after_pass)),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    argparse.ArgumentParser(
        prog="python -m harness.failures", description="Print what the agent did, from the tool logs."
    ).parse_args(argv)
    print(table(json.loads(RESULTS.read_text())["rows"]))
    return 0


def _last_test(log: list[str]) -> str | None:
    runs = [outcome(line) for line in log if line.startswith("run_tests")]
    return runs[-1] if runs else None


if __name__ == "__main__":
    raise SystemExit(main())
