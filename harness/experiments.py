import argparse
import json
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path

from harness.agent import agent, ollama, one_shot
from harness.stats import mcnemar, wilson
from harness.tasks import grade, load_tasks, prepare

MODELS = ("qwen2.5-coder:7b", "llama3.1:8b")
VARIANTS = ("one-shot", "agent", "agent + tests", "agent + file")
RESULTS = Path("results/results.json")


def attempt(model: str, variant: str, task) -> dict:
    chat = ollama(model)
    with tempfile.TemporaryDirectory() as workdir:
        workdir = Path(workdir)
        prepare(task, workdir)
        started = time.perf_counter()
        if variant == "one-shot":
            run = one_shot(chat, task, workdir)
        else:
            run = agent(chat, task, workdir, with_tests=variant == "agent + tests", with_file=variant == "agent + file")
        return {
            "task": task.name,
            "passed": grade(task, workdir),
            "steps": run.steps,
            "reason": run.reason,
            "bad_calls": run.bad_calls,
            "log": run.log,
            "seconds": time.perf_counter() - started,
        }


def summary(rows: list[dict]) -> dict:
    """Pass rate with a Wilson interval per model and variant, and McNemar tests between variants."""
    out = {}
    for model in MODELS:
        out[model] = {}
        by_variant = {
            v: {r["task"]: r["passed"] for r in rows if r["model"] == model and r["variant"] == v} for v in VARIANTS
        }
        for variant, passed in by_variant.items():
            if passed:
                k, n = sum(passed.values()), len(passed)
                out[model][variant] = {"passed": k, "tasks": n, "rate": k / n, "ci": wilson(k, n)}
        pairs = (
            ("one-shot", "agent + tests"),
            ("agent", "agent + tests"),
            ("one-shot", "agent + file"),
            ("agent", "agent + file"),
        )
        for a, b in pairs:
            pa, pb = by_variant[a], by_variant[b]
            # A resumed run saves after every task, so the second variant may be only partly done.
            both = pa.keys() & pb.keys()
            if both:
                only_a = sum(pa[t] and not pb[t] for t in both)
                only_b = sum(pb[t] and not pa[t] for t in both)
                out[model][f"{a} vs {b}"] = {"only_first": only_a, "only_second": only_b, "p": mcnemar(only_a, only_b)}
    return out


def main(argv: Sequence[str] | None = None) -> int:
    argparse.ArgumentParser(
        prog="python -m harness.experiments", description="Run every model, variant and task."
    ).parse_args(argv)
    RESULTS.parent.mkdir(exist_ok=True)
    rows = json.loads(RESULTS.read_text())["rows"] if RESULTS.exists() else []
    done = {(r["model"], r["variant"], r["task"]) for r in rows}
    for model in MODELS:
        for variant in VARIANTS:
            for task in load_tasks():
                if (model, variant, task.name) in done:
                    continue
                rows.append({"model": model, "variant": variant} | attempt(model, variant, task))
                RESULTS.write_text(json.dumps({"rows": rows, "summary": summary(rows)}, indent=2))
                print(model, variant, task.name, rows[-1]["passed"], rows[-1]["reason"], flush=True)
    print(json.dumps(summary(rows), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
