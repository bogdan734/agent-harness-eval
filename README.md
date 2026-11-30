# agent-harness-eval: does a tool loop help a small local model fix bugs?

![Two local models on twenty bug-fix tasks, one reply against an agent loop](assets/card.png)

Twenty small bugs, each with a one-paragraph report, one visible test and hidden tests the model never sees. Two local models of 7 to 8 billion parameters try to fix them four ways: in one reply, in an agent loop with file tools, in the same loop with a tool that runs the visible test, and in the loop with the file already in its first prompt. Every attempt is graded on the hidden tests, with an interval on every rate and a paired test on every comparison.

## Quick start

```bash
pip install -r requirements.txt
ollama pull qwen2.5-coder:7b
ollama pull llama3.1:8b
python -m harness.experiments   # 160 attempts, about 42 minutes on one T4; resumes where it stopped
python -m harness.plot          # redraws assets/pass_rate.png
python -m harness.failures      # the table of tool calls below
scripts/check                   # ruff and the tests
```

The fixes a model writes are executed by pytest on your machine with a 30 second limit. The tasks are tiny, but there is no sandbox: use a container if that matters to you.

## Setup

- **Tasks** ([`tasks/`](tasks)): 20 single-file Python bugs written for this repo (an off-by-one in a binary search, an LRU cache that evicts the wrong key, a leap-year rule that forgets centuries). Each has `issue.md`, the broken module, one visible test, a reference solution and 3 hidden tests on average (65 in total). A test checks that every module fails as shipped and passes with its solution.
- **One-shot** ([`harness/agent.py`](harness/agent.py)): the prompt holds the issue, the module and the visible test. The model returns the whole corrected file in one reply.
- **Agent**: the model gets the issue and the two file names, then calls tools as plain JSON, one per reply: `read_file`, `edit_file` (replace a text that occurs once), `write_file`, `finish`. Up to 12 steps. Paths outside the project folder are refused.
- **Agent + tests**: the same loop with `run_tests`, which runs the visible test and returns pytest's output.
- **Agent + file**: the loop without `run_tests`, whose first prompt holds the module and the visible test, as in one-shot. The fix still has to come back as a tool call.
- **Grading** ([`harness/tasks.py`](harness/tasks.py)): the model's version of the module is copied to a fresh folder next to the visible and hidden tests. Solved means all of them pass. The workspace the model works in never contains the hidden tests or the solution.
- **Models**: `qwen2.5-coder:7b` and `llama3.1:8b` from the Ollama registry (both Q4_K_M), Ollama 0.40.19 on one Tesla T4, temperature 0, seed 0, 8k context.
- **Statistics** ([`harness/stats.py`](harness/stats.py)): Wilson 95% interval for each pass rate, exact McNemar test for each pair of variants on the same tasks.

## Results

| Model | One-shot | Agent | Agent + tests | Agent + file |
|---|---|---|---|---|
| qwen2.5-coder:7b | 14 of 20, 70% (48 to 85) | 3 of 20, 15% (5 to 36) | 4 of 20, 20% (8 to 42) | 5 of 20, 25% (11 to 47) |
| llama3.1:8b | 13 of 20, 65% (43 to 82) | 5 of 20, 25% (11 to 47) | 4 of 20, 20% (8 to 42) | 5 of 20, 25% (11 to 47) |

Tasks solved on the hidden tests, with the Wilson 95% interval in percent.

| Paired comparison | Only the first solved | Only the second solved | McNemar p |
|---|---|---|---|
| qwen: one-shot against agent + tests | 10 | 0 | 0.002 |
| llama: one-shot against agent + tests | 9 | 0 | 0.004 |
| qwen: agent against agent + tests | 0 | 1 | 1.0 |
| llama: agent against agent + tests | 2 | 1 | 1.0 |
| qwen: one-shot against agent + file | 9 | 0 | 0.004 |
| llama: one-shot against agent + file | 8 | 0 | 0.008 |
| qwen: agent against agent + file | 1 | 3 | 0.63 |
| llama: agent against agent + file | 2 | 2 | 1.0 |

![Pass rate by model and variant](assets/pass_rate.png)

## What the models did with the tools

`python -m harness.failures` reads the tool log of every attempt in [`results/results.json`](results/results.json):

| Model | Variant | Tool calls | Failed | Old text not in the file | Changed a file it had not read | Repeated a call 3 times | Finished after the visible test passed | of them solved |
|---|---|---|---|---|---|---|---|---|
| qwen2.5-coder:7b | agent | 151 | 82% | 78% | 18 of 20 | 9 of 20 | 0 | 0 |
| qwen2.5-coder:7b | agent + tests | 172 | 70% | 62% | 17 of 20 | 9 of 20 | 9 | 4 |
| llama3.1:8b | agent | 126 | 51% | 46% | 15 of 20 | 11 of 20 | 0 | 0 |
| llama3.1:8b | agent + tests | 188 | 51% | 40% | 20 of 20 | 14 of 20 | 10 | 4 |
| qwen2.5-coder:7b | agent + file | 45 | 27% | 0% | — | 2 of 20 | 0 | 0 |
| llama3.1:8b | agent + file | 75 | 33% | 12% | — | 4 of 20 | 0 | 0 |

In agent + file the module is in the first prompt, so the reading column does not apply, and there is no test tool.

## What the numbers say

- **One reply beat every loop for both models.** One-shot solved 65 to 70% of the tasks, the loops 15 to 25%. No task was solved by a loop and missed by one-shot.
- **The models edit code they have not read.** In 15 to 20 of 20 attempts the first change comes before the file is opened. The `old` text of the edit is then a guess, and 40 to 78% of all tool calls fail because that text is not in the file.
- **They repeat a failing call.** In 9 to 14 of 20 attempts the same call with the same result occurs three times in a row, and the 12 steps run out.
- **Test feedback changed nothing measurable**: 20% with it for both models, 15% and 25% without. The models did call `run_tests` (in 11 and 18 of 20 attempts). When they finished on a green visible test, the task was solved in 4 of 9 and 4 of 10 cases, so one visible assertion is a weak stop signal.
- **Reading is not where the loop loses.** With the module and the visible test in its first prompt, each model applied an edit in 19 of 20 attempts and finished in 18 and 19; only 0 and 12% of its tool calls hit old text missing from the file. It fixed 5 of 20 tasks, against 14 and 13 when the same content came in a one-shot prompt. What still differs is the protocol: tool instructions in the prompt, and a fix that travels as text inside a JSON call instead of a whole file in plain text. Aider measured lower pass rates for code returned inside JSON (2024, see References). This run does not separate the instructions from the JSON.

## What this does not show

Twenty tasks give wide intervals: the gap between one-shot and the loop is clear, differences of one or two tasks between the loop variants are not. Each attempt ran once at temperature 0. The bugs are small and live in one file, where pasting the file into the prompt is possible at all. The loop is deliberately minimal: no instruction to read first, no native tool-calling API, no retry policy, so a better harness would raise the loop's numbers. Models of this size are the subject here, and nothing above says a larger model behaves the same way. An earlier run of the same harness on an M3 Max, with Llama as a 4-bit MLX build, gave the same picture: 75% and 60% in one shot, 15% in the loop, 20% with tests.

## References

- Jimenez et al., 2023. [SWE-bench: Can Language Models Resolve Real-World GitHub Issues?](https://arxiv.org/abs/2310.06770) (grading on tests the model does not see).
- Hui et al., 2024. [Qwen2.5-Coder Technical Report](https://arxiv.org/abs/2409.12186).
- Gauthier, 2024. [LLMs are bad at returning code in JSON](https://aider.chat/2024/08/14/code-in-json.html) (aider's benchmark of code in JSON against plain text).

## License

Apache-2.0, see [LICENSE](LICENSE). The models keep their own licenses and are pulled by Ollama, not redistributed.
