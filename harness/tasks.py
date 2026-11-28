import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"
TEST_TIMEOUT = 30


@dataclass(frozen=True)
class Task:
    name: str
    root: Path
    module: str  # the file the agent must fix, e.g. "stats.py"

    @property
    def issue(self) -> str:
        return (self.root / "issue.md").read_text().strip()


def load_tasks(root: Path = TASKS_DIR) -> list[Task]:
    tasks = []
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        module = next(p.name for p in d.glob("*.py") if p.name not in ("solution.py", "test_visible.py"))
        tasks.append(Task(d.name, d, module))
    return tasks


def prepare(task: Task, workdir: Path) -> None:
    """What the agent sees: the issue, the buggy module and one visible test. Never the hidden tests
    or the reference solution."""
    for name in ("issue.md", task.module, "test_visible.py"):
        shutil.copy(task.root / name, workdir / name)


def run_tests(workdir: Path, test_files: list[Path]) -> tuple[bool, str]:
    """pytest in a subprocess with a timeout; returns (passed, last lines of output)."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *map(str, test_files)],
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT,
            env={"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"},
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"tests timed out after {TEST_TIMEOUT}s"
    output = (result.stdout + result.stderr).strip().splitlines()
    return result.returncode == 0, "\n".join(output[-40:])


def grade(task: Task, workdir: Path) -> bool:
    """Copy only the agent's version of the module next to the visible and hidden tests, then run them."""
    with tempfile.TemporaryDirectory() as fresh:
        fresh = Path(fresh)
        shutil.copy(workdir / task.module, fresh / task.module)
        shutil.copy(task.root / "test_visible.py", fresh / "test_visible.py")
        shutil.copy(task.root / "hidden" / "test_hidden.py", fresh / "test_hidden.py")
        passed, _ = run_tests(fresh, [Path("test_visible.py"), Path("test_hidden.py")])
        return passed
