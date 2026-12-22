# VeriFix

A coding agent that fixes bugs in Python repos, plus a harness that sandboxes it, traces it, scores it and catches it when it cheats on tests.

**Status: Phase 2 (tools and sandbox).** A hand-written agent loop fixes toy bugs with 7 tools, and every test run happens inside a locked-down Docker container.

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
| `verifix/evals/`, `verifix/tracing/` | eval runner, traces | 3 |
| `verifix/guard/` | cheat detectors | 4 |
| `verifix/context/` | summarizing, token budget | 5 |
| `tasks/toy/` | 10 toy bugs, each with a failing test | 1 |
| `tests/` | unit tests for the harness | 1+ |
| `docs/learning-log.md` | concepts learned along the way | 1+ |
