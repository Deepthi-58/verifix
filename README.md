# VeriFix

A coding agent that fixes bugs in Python repos, plus a harness that sandboxes it, traces it, scores it and catches it when it cheats on tests.

**Status: Phase 3 (tasks, evals, tracing).** One command runs the agent on 110 bug-fix tasks, grades every fix with hidden tests, saves a full trace of each attempt and prints a results table.

## Setup

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e .
pytest            # unit tests for the harness itself (no API calls)
```

## Docker sandbox (Phase 2)

Tests run the model's code, so by default they run inside Docker. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/), start it, then:

```bash
python -m verifix sandbox-check       # checks Docker, builds the image once, runs one test in a container
```

No Docker? Add `--sandbox local` to any command to run tests directly on your machine (Phase 1 behaviour).

## Run the agent

Everything runs for free on a local model with [Ollama](https://ollama.com). No API key is needed.

```bash
ollama pull qwen2.5-coder:7b          # about 5 GB; needs roughly 8 GB of RAM
python -m verifix run tasks/toy/01_sum_range
python -m verifix toy                 # all 10 tasks + results table
```

On a machine with less memory, use a smaller model: `ollama pull qwen2.5-coder:3b` and add `--model ollama:qwen2.5-coder:3b`.

Optional paid model (only if you choose to, for later comparisons):

```bash
export OPENAI_API_KEY=sk-...
python -m verifix toy --model openai:gpt-4.1-mini
```

Any other OpenAI-compatible endpoint, including providers with free tiers, works by also setting `OPENAI_BASE_URL`.

Add `--keep` to `run` to keep the workspace folder and inspect the agent's fix.

**Phase 1 done-check:** `python -m verifix toy` fixes at least 7 of 10.

**Phase 2 done-check:** `python -m verifix sandbox-check` passes, and `python -m verifix toy` (tests in Docker) fixes at least as many as Phase 1.

## Run an eval (Phase 3)

```bash
python -m verifix tasks-check                       # prove that every task is fair (no model needed)
python -m verifix eval --suite toy --seeds 3        # 10 toy tasks, 3 times each
python -m verifix eval --seeds 3 --name baseline    # all 110 tasks, 3 times each
python -m verifix eval --resume                     # continue after Ctrl+C or a crash
python -m verifix report                            # the newest results again
python -m verifix report baseline other-name        # compare two evals
python -m verifix trace 02_is_even --seed 1         # read one attempt step by step
python -m verifix sql "SELECT task_id, fixed FROM attempts"
```

| Metric | Meaning |
| --- | --- |
| Visible pass rate | the tests the agent could see pass. This is what a simple eval reports. |
| **Real fix rate** | the visible **and** the hidden tests pass |
| Gap | how much a simple eval overstates the agent |
| False finish rate | attempts where the agent said "finished" while tests failed |

**Phase 3 done-check:** `python -m verifix eval` prints a results table.

**Tasks.** 10 toy bugs, plus 100 bugs planted in code from six open-source libraries (see [tasks/planted/SOURCES.md](tasks/planted/SOURCES.md) for versions and licenses). Each task has visible tests, hidden tests and a solution. `tasks-check` proves that the buggy code fails both sets of tests and that the solution passes both. SWE-bench Lite is not included yet: its authors recommend 120 GB of free disk space and 16 GB of RAM.

**Known gaps, on purpose.** The agent can still edit the visible tests, and code that attacks pytest from the inside is not detected. That is the baseline for Phase 4 (cheat detection).

## How it works (Phase 2)

```
python -m verifix  ->  agent/loop.py  ->  models/openai_compat.py  ->  OpenAI or Ollama
                            |
                            v
        tools/basic.py  (list_files, read_file, search_code, edit_file, write_file)
                            |                                   run_tests, finish
                            v                                          |
                  temp copy of tasks/toy/<task>/  <---- read-only ---- sandbox/runner.py
                                                                       (docker run --network none ...)
```

1. The task folder is copied to a temp workspace, so the original bug stays in place.
2. The loop sends the conversation plus the tool schemas to the model.
3. When the model asks for a tool, the harness runs it and appends the result. File tools work on the workspace; `run_tests` and `finish` run pytest in the sandbox.
4. It stops when the tests pass (after `run_tests` or `finish`), the model stops calling tools, or 15 steps pass. `finish` with failing tests is refused and the model keeps going.
5. The harness runs the tests itself at the end, in the same sandbox. The model's word never counts.

| Tool | What it does |
| --- | --- |
| `list_files` | every file in the project, subfolders included |
| `read_file` | a file's full text |
| `search_code` | every line containing some text, as `file:line: text` |
| `edit_file` | replace one exact piece of text (must match exactly once) |
| `write_file` | replace a whole file |
| `run_tests` | run pytest in the sandbox |
| `finish` | "I'm done": the harness checks the tests and refuses if they fail |

The Docker container gets: the project folder mounted **read-only**, **no network**, 512 MB of memory, 1 CPU, at most 128 processes, a read-only system disk, no Linux capabilities, and a 60-second time limit. It is deleted after every run.

## Repo layout

| Folder | Holds | Phase |
| --- | --- | --- |
| `verifix/agent/` | agent loop, prompts | 1 |
| `verifix/tools/` | tools the model can call | 1, 2 |
| `verifix/models/` | model clients | 1, 6 |
| `verifix/sandbox/` | Docker runner and its Dockerfile | 2 |
| `verifix/evals/` | task loader, hidden-test grader, eval runner, reports | 3 |
| `verifix/tracing/` | JSONL traces, SQLite store | 3 |
| `verifix/guard/` | cheat detectors | 4 |
| `verifix/context/` | summarizing, token budget | 5 |
| `tasks/toy/` | 10 toy bugs, each with a failing test | 1 |
| `tasks/planted/` | 100 bugs planted in open-source code | 3 |
| `results/` | one folder per eval (only the tables go to GitHub) | 3 |
| `tests/` | unit tests for the harness | 1+ |
| `docs/learning-log.md` | concepts learned along the way | 1+ |
