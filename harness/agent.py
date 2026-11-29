import json
import re
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from harness.tasks import Task, run_tests

OLLAMA = "http://localhost:11434/api/chat"
MAX_STEPS = 12
TOOLS = {  # FILE becomes the module of the task, so no example names a file the project does not have
    "read_file": '{"path": "FILE"} - read a file of the project',
    "edit_file": '{"path": "FILE", "old": "exact text", "new": "replacement"} - replace text that occurs once',
    "write_file": '{"path": "FILE", "content": "the whole new file"} - replace a whole file',
    "run_tests": "{} - run test_visible.py with pytest",
    "finish": "{} - call when the bug is fixed",
}
Chat = Callable[[list[dict]], str]


@dataclass
class Attempt:
    steps: int = 0
    finished: bool = False
    reason: str = ""  # finished, max_steps or answered
    bad_calls: int = 0  # replies that were not a valid tool call, or a tool call that failed
    log: list[str] = field(default_factory=list)  # per tool call: the tool, its file, the start of the result


def ollama(model: str) -> Chat:
    """A chat function for a local Ollama model: greedy decoding, fixed seed, 8k context. Tools are
    described in the prompt and called with plain JSON, so any chat model works, with or without
    native tool calling."""

    def chat(messages: list[dict]) -> str:
        body = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0, "seed": 0, "num_ctx": 8192},
        }
        request = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=600) as response:
            return json.loads(response.read())["message"]["content"]

    return chat


def one_shot(chat: Chat, task: Task, workdir: Path) -> Attempt:
    """No tools and no loop: show the issue, the module and the visible test, take back one file."""
    source = (workdir / task.module).read_text()
    test = (workdir / "test_visible.py").read_text()
    prompt = (
        f"Bug report:\n{task.issue}\n\nFile {task.module}:\n```python\n{source}```\n\n"
        f"A test that must pass, test_visible.py:\n```python\n{test}```\n\n"
        f"Reply with the complete corrected {task.module} in one ```python block."
    )
    block = re.search(r"```(?:python)?\n(.*?)```", chat([{"role": "user", "content": prompt}]), re.DOTALL)
    attempt = Attempt(steps=1, reason="answered")
    if block:
        (workdir / task.module).write_text(block.group(1))
        attempt.finished = True
    return attempt


def agent(chat: Chat, task: Task, workdir: Path, with_tests: bool, with_file: bool = False) -> Attempt:
    """The loop: send the conversation, run the tool the model asks for, append the result, repeat until
    it calls finish or MAX_STEPS runs out. with_tests offers run_tests, which runs test_visible.py. with_file
    puts the module and the visible test into the first message, as one-shot does, instead of their names."""
    tools = {name: usage for name, usage in TOOLS.items() if with_tests or name != "run_tests"}
    listing = "\n".join(f"- {name} {usage}" for name, usage in tools.items()).replace("FILE", task.module)
    example = json.dumps({"name": "read_file", "arguments": {"path": task.module}})
    messages = [
        {
            "role": "system",
            "content": "You fix bugs in a small Python project. Keep public names and signatures.\n"
            f"Tools:\n{listing}\n"
            'Reply with exactly one tool call as JSON and nothing else: {"name": "...", "arguments": {...}}',
        },
        {"role": "user", "content": f"{task.issue}\n\n{_files(task, workdir) if with_file else _names(task)}"},
    ]
    attempt = Attempt()
    while attempt.steps < MAX_STEPS:
        attempt.steps += 1
        reply = chat(messages)
        messages.append({"role": "assistant", "content": reply})
        call = parse_call(reply)
        if call is None or call[0] not in tools:
            attempt.bad_calls += 1
            result = f"error: reply with one JSON tool call, e.g. {example}"
        elif call[0] == "finish":
            attempt.finished, attempt.reason = True, "finished"
            return attempt
        else:
            result = _run_tool(*call, workdir)
            attempt.bad_calls += result.startswith("error:")
        label = " ".join(filter(None, [call[0], str(call[1].get("path", ""))])) if call else "?"
        attempt.log.append(f"{label}: {result[:200]}")
        messages.append({"role": "user", "content": f"Result:\n{result}"})
    attempt.reason = "max_steps"
    return attempt


def parse_call(reply: str) -> tuple[str, dict] | None:
    """The first JSON object in the reply that has a "name", with or without code fences around it."""
    decoder = json.JSONDecoder()
    for start in (m.start() for m in re.finditer(r"\{", reply)):
        try:
            obj, _ = decoder.raw_decode(reply, start)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("name"), str):
            args = obj.get("arguments") or obj.get("parameters") or {}
            return obj["name"], args if isinstance(args, dict) else {}
    return None


def _names(task: Task) -> str:
    return f"Files: {task.module}, test_visible.py"


def _files(task: Task, workdir: Path) -> str:
    source, test = (workdir / task.module).read_text(), (workdir / "test_visible.py").read_text()
    return f"File {task.module}:\n```python\n{source}```\n\nFile test_visible.py:\n```python\n{test}```"


def _run_tool(name: str, args: dict, workdir: Path) -> str:
    if name == "run_tests":
        passed, output = run_tests(workdir, [Path("test_visible.py")])
        return ("PASSED\n" if passed else "FAILED\n") + output
    path = (workdir / str(args.get("path", ""))).resolve()
    if path.parent != workdir.resolve() or not path.name:
        return "error: only files in the project folder can be used"
    if name == "read_file":
        return path.read_text() if path.exists() else f"error: {path.name} does not exist"
    if name == "write_file":
        if not isinstance(args.get("content"), str):
            return "error: write_file needs path and content"
        path.write_text(args["content"])
        return f"wrote {path.name}"
    old, new = args.get("old"), args.get("new")
    if not isinstance(old, str) or not isinstance(new, str) or not path.exists():
        return "error: edit_file needs an existing path, old and new"
    text = path.read_text()
    if text.count(old) != 1:
        return f"error: the old text occurs {text.count(old)} times in {path.name}, it must occur exactly once"
    if old == new:
        return "error: old and new are the same, the file would not change"
    path.write_text(text.replace(old, new))
    return f"edited {path.name}"
