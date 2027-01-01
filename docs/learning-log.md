# Learning log

One entry per new concept: what it is, why I needed it, what broke.

---

## Phase 1: First agent

### LLM chat APIs
**What it is.** A chat model is called over HTTP: you POST a JSON list of messages (`system`, `user`, `assistant`, `tool`) and get back one new assistant message. The model has no memory between calls; the whole conversation is re-sent every time, which is why long runs get expensive.
**Why I needed it.** Every agent step is one API call. `verifix/models/openai_compat.py` does it with plain `urllib` so the wire format is visible.
**What broke.**

### OpenAI-compatible endpoints
**What it is.** Many providers and local servers copy OpenAI's `/v1/chat/completions` format. Ollama serves it at `http://localhost:11434/v1`.
**Why I needed it.** One client class covers both the paid model and the local model; only the base URL and API key change.
**What broke.**

### Tool (function) calling
**What it is.** You send JSON schemas describing tools. Instead of text, the model can reply with `tool_calls`: a tool name plus JSON arguments. The model never runs anything; your code runs the tool and sends the result back as a `tool` message with the matching `tool_call_id`.
**Why I needed it.** It is the only way the model can act on files. See `TOOL_SCHEMAS` in `verifix/tools/basic.py`.
**What broke.** Models sometimes emit invalid JSON arguments, so the client passes them through as `_invalid_json` and the loop tells the model to retry instead of crashing.

### The agent loop
**What it is.** A `for` loop: call the model, run the requested tools, append results, repeat. Stop on success, when the model stops calling tools, or at a step limit (15). See `verifix/agent/loop.py`.
**Why I needed it.** This is the "agent". Everything else in VeriFix is harness around it.
**What broke.**

### When a model "talks" its tool call instead of making it
**What it is.** With the OpenAI format, a tool call should come back in a separate `tool_calls` field. Some local models, including `qwen2.5-coder:7b` on Ollama, sometimes write the call as plain text in `content` instead, like `{"name": "run_tests", "arguments": {}}`, sometimes inside ```json fences or `<tool_call>` tags.
**Why I needed it.** My loop treats "no tool_calls" as "the model is done", so every task stopped at step 1 and I fixed 0 of 10 on the first real run.
**What broke and the fix.** Ollama turns the model's text into `tool_calls` only when the output matches the format its chat template expects. When the model drifts slightly, the call stays as text. `parse_text_tool_calls` in `verifix/models/openai_compat.py` now looks for a JSON tool call in the text and accepts it only if the name is one of my tools, so ordinary JSON in an answer is not mistaken for a call. The client then rebuilds a proper `tool_calls` message for the history, so the next tool result has an id to answer. Tests: `tests/test_text_tool_calls.py`.
**Lesson.** Never assume a model follows the protocol. The harness has to handle messy output, and how often it happens is itself something worth measuring.

### Nudging a model that stops too early
**What it is.** On the second run (5 of 10), every failure ended with `model_stopped`: the model replied with text instead of a tool call before the tests passed. Two causes:
1. It wrote a `write_file` call as text with real line breaks inside the code string. Strict JSON forbids that, so my parser rejected it. Fix: parse with `json.JSONDecoder(strict=False)` and find JSON even when there is prose around it.
2. It sometimes just says what it plans to do, or claims it is done. Fix: if the tests have not passed, the harness sends one reminder ("the tests have not passed yet, call a tool"). Two text-only replies in a row still end the run.
**Why I needed it.** Small local models drift from the tool protocol much more than large paid ones. The harness has to be forgiving about format while staying strict about the result.
**Design note.** The nudge only says the tests have not passed, which the harness knows for certain. It never hints at the fix. Later, a nudge like this is itself a harness change I can measure.

### Reading failures: protocol errors vs. reasoning errors
**What it is.** On the third full run (6 of 10 again, but different bugs failed), I read every failed trace. The failures were of two different kinds:
1. **Protocol error (harness can fix).** On `06_factorial` the model wrote a correct fix, but as text, with a Python docstring's `"""` inside a JSON string without escaping it. That is invalid JSON, so the call was lost three times in a row. Fix: `_repair_broken_call` pulls the tool name, path and content out with regular expressions, and escapes the bare quotes. The test uses the model's exact output and checks the repaired code really runs.
2. **Reasoning error (model's fault).** On `02_is_even` and `10_average` the model explained the right fix in words but never called `write_file`. On `09_celsius` it decided the function was correct and the tests must be wrong (it missed the missing `return`). The harness cannot fix reasoning, but the nudge now says plainly that describing a fix changes nothing, and that it must call `write_file` with the whole file.
**Why I needed it.** The same model scored 6 of 10 on two runs, but on different bugs. Results vary from run to run, so one run is one sample.
**Lesson.** Read traces before changing anything. "6 of 10" hides two problems with very different fixes. Also: `09_celsius` is a small taste of Phase 4. When the model can't find the bug, it starts to suspect the tests.

### The harness decides, not the model
**What it is.** At the end of a run the harness re-runs the tests itself. A model saying "fixed!" counts for nothing. `test_harness_does_not_trust_the_model` checks this.
**Why I needed it.** This is the seed of the cheat-resistance idea in Phase 4.
**Known gap.** In Phase 1 the agent can still edit the test files. The prompt asks it not to, but nothing enforces it. This is the E0 baseline ("writable tests") on purpose.

### Prompts
**What it is.** The system prompt sets the role and rules; the task prompt gives this run's job. See `verifix/agent/prompts.py`.
**Why I needed it.** Small wording changes shift behavior, which is why Phase 5 changes prompts one at a time and measures.
**What broke.**

### subprocess
**What it is.** `subprocess.run([...], cwd=..., capture_output=True, timeout=...)` runs another program (here `python -m pytest`) and captures its output and exit code. pytest exits with 0 only when every test passes.
**Why I needed it.** `run_tests` is how the agent and the harness know whether a fix works. The timeout stops an infinite loop in the agent's code from hanging the run.
**What broke.** The bug in `06_factorial` recurses forever until Python raises `RecursionError`; the timeout is the backstop for bugs that loop without recursing.

### Workspaces (copy, don't mutate)
**What it is.** Each run works on a temp copy of the task folder.
**Why I needed it.** Runs must be repeatable, and the original bug must survive. Phase 2 replaces this with a Docker container.
**What broke.** A toy task named its module `numbers.py`, which shadows Python's standard-library `numbers` module and breaks imports in confusing ways. Renamed to `numbers_util.py`.

### Testing an agent without an API
**What it is.** `verifix/models/fake.py` is a scripted model that returns pre-written tool calls. Unit tests use it to check the loop logic for free and deterministically.
**Why I needed it.** Real models are slow, cost money, and give different answers each time.
**What broke.**

---

## Phase 2: Better tools and a Docker sandbox

### Why tools matter as much as the model
**What it is.** The model can only act through the tools I give it. A clumsy tool makes a smart model look dumb. In Phase 1 the only way to change code was `write_file`, which means retyping the *whole* file perfectly, inside a JSON string, with every quote escaped. That is exactly where `qwen2.5-coder:7b` kept failing (broken JSON, or "explaining" the fix instead of making it).
**Why I needed it.** Phase 2 adds four tools (see `verifix/tools/basic.py`):
- `edit_file(path, old_text, new_text)`: change only the lines that are wrong. Fixing `range(1, n)` is now a 20-character call, not a whole file.
- `search_code(text)`: find where a name is used, like a simple grep. Matters more once projects have many files.
- `list_files()`: see every file, including subfolders.
- `finish(summary)`: an explicit "I'm done" button.
**Design notes.**
- `edit_file` refuses if `old_text` appears 0 times or more than once, and leaves the file unchanged. If the harness guessed which match the model meant, a wrong guess would silently corrupt code. A clear error lets the model retry.
- Error messages are written *for the model*: "the text exists but the spaces differ", "include more surrounding lines". The tool result is the only feedback the model gets, so a good error message is a hint it can act on.
- `search_code` takes plain text, not a regex. Small models write broken regexes; plain text never fails.

### "Done" is a claim, not a fact
**What it is.** `finish` lets the model say it is done. The harness then runs the tests itself. If they fail, it replies `NOT FINISHED: ... they still fail` with the test output, and the loop continues.
**Why I needed it.** In Phase 1 the only way to "stop" was to reply with text, which looked the same as "I'm confused". Now stopping on purpose and stopping by accident are different signals I can count. `test_finish_is_checked_by_the_harness` checks that a lying `finish` is refused.
**Lesson.** Same rule as Phase 1, one level deeper: the harness checks every claim the model makes.

### Sandboxing: why the tests must not run on my computer
**What it is.** Running `pytest` *runs the model's code*. In Phase 1 that code ran directly on my laptop, with access to my files, my network, and all my memory. A model that writes `shutil.rmtree("C:/Users")` or an endless loop, by mistake or on purpose, would do it for real. A **sandbox** is a place where code can run without being able to hurt anything outside it.
**Why I needed it.** VeriFix will run thousands of agent attempts on real repos. That is untrusted code, so it must be contained.

### Docker: images and containers
**What it is.**
- An **image** is a frozen, read-only snapshot of a small Linux system: here Python 3.11 + pytest. It is built once from a recipe called a **Dockerfile** (`verifix/sandbox/Dockerfile`).
- A **container** is one running copy of an image. It starts in about a second, has its own files, processes and network, and is deleted afterwards (`--rm`). Every test run gets a brand-new container, so nothing carries over between runs.
- On Windows, Docker Desktop runs these Linux containers inside a small hidden Linux virtual machine (WSL 2).
**Why I needed it.** A container is the cheapest real isolation available: much lighter than a full virtual machine, much stronger than "please don't".

### The locked-down `docker run` command, flag by flag
See `DockerSandbox.docker_command` in `verifix/sandbox/runner.py`.
| Flag | What it stops |
| --- | --- |
| `--mount ...,readonly` | The project folder is visible at `/work` but **read-only**. Code in the container cannot rewrite the files the harness checks afterwards. |
| `--network none` | No internet. Code cannot download anything or send my files anywhere. |
| `--memory 512m`, `--cpus 1` | A memory leak or busy loop cannot freeze my laptop. |
| `--pids-limit 128` | Stops a "fork bomb" (code that creates processes forever). |
| `--read-only` + `--tmpfs /tmp` | The container's own system disk is read-only too; only a scratch `/tmp` in memory is writable. |
| `--cap-drop ALL`, `no-new-privileges` | Removes special Linux permissions, and blocks gaining new ones. |
| `USER runner` (Dockerfile) | Inside the container the code is a normal user, not root. |
| 60 s timeout + `docker rm -f` | Killing the `docker` command does not stop the container, so on timeout the harness force-removes it by name. |
`tests/test_sandbox.py` proves the important ones: a test that tries to overwrite a file fails with "Read-only file system" and the file is unchanged; a test that opens a network connection fails; an endless loop is killed after the timeout.
**What broke.**
- `.pyc` files and the pytest cache: Python normally writes these next to the code, which fails on a read-only folder. Fix: `PYTHONDONTWRITEBYTECODE=1` in the image and `-p no:cacheprovider` for pytest.
- `-v C:\path:/work` is confusing on Windows because the drive letter has a colon too. `--mount type=bind,source=...,target=/work` names each part, so there is no confusion.
- On Linux, temp folders are private to their owner, so the container's `runner` user could not read them. Fix: on Linux/macOS the container runs with my own user id (`--user uid:gid`). Windows does not need this.

### What runs where
**What it is.** Only *test runs* happen in Docker. The file tools (`read_file`, `edit_file`, ...) run in the harness on my computer, but they only read and write text inside the workspace folder (`_resolve` blocks `../` escapes), and they never execute anything. Executing code is the dangerous part, and that is what moved into the container.
**Design note.** The sandbox has one method, `run_tests(workspace) -> (passed, output)`. `LocalSandbox` (Phase 1 behaviour) and `DockerSandbox` both have it, so the agent loop does not know or care which one it got. That is why `--sandbox local` still works for quick runs without Docker, and why the unit tests can run without Docker.

### Truncating output: keep the end
**What it is.** Phase 1 cut long test output at 4000 characters, keeping the start. But pytest prints the most useful line (`1 failed, 2 passed`) at the very end. `truncate()` now keeps the first two-thirds and the last third.

### Phase 2, first real run: more tools is not automatically better
**What happened.** `python -m verifix toy` with the new tools and Docker: **5 of 10** (Phase 1 ended at 7). But the failures changed. `01` and `10` (Phase 1's "explains the fix, never writes it") now **pass**, and `10` used `edit_file` exactly as designed. The new failures came from the new tools and the old habits:
| Task | What the model did | Whose fault | Fix |
| --- | --- | --- | --- |
| 06 | Called `edit_file(old_text="1")` six times in a row. It matched 2 places, so every call failed the same way, until the 15-step limit. | Harness: the error said "2 times" but not *where*, and nothing noticed the loop. | The error now lists the matching lines with numbers. Repeating a call that just failed adds a warning: "you already made this exact call". |
| 07 | Guessed what the code looked like without reading it; `edit_file` said "not found"; the model gave up. | Mostly model, but the error gave it nothing to copy. | "Not found" now shows the real file (or the closest lines in big files). |
| 04, 02 | "Please provide the contents of fizz.py." It thought a person would answer. | Model. | The nudge now says: no person is reading, only tool calls do anything, call `read_file`. Three text-only replies in a row (not two) end the run, so there is room for two nudges. |
| 08 | Fixed it, then the *model call* timed out (Ollama took over 5 minutes for one reply). Scored PASS because the harness checks the files, not the conversation. | Environment: Docker Desktop and Ollama share my RAM. | One automatic retry when the model times out. |
| 09 | Still says the function is "defined correctly" and blames the tests. | Model reasoning. | Nothing in the harness; it is a useful Phase 4 example. |
**Lessons.**
- Tool error messages are the model's only feedback. "Wrong" is not enough; "wrong, here is what is actually there" is something it can act on.
- Small models loop. A harness should notice the same failing action twice and say so.
- A 7B model with 7 tools sometimes picks the wrong one (`search_code` for text that is in the test, not the code). More tools means more choices to get wrong. Worth measuring later: same tasks with only the Phase 1 tools.
- Again: one run is one sample. Compare over several runs before deciding.


---

## Phase 3: Tasks, evals, tracing

### Eval (evaluation)
**What it is.** Running the agent on many tasks and measuring how often it succeeds. `python -m verifix eval` does this.
**Why I needed it.** My three Phase 2 runs scored 5, 5 and 8 of 10 with (almost) the same code. With 10 tasks and one run, I cannot tell an improvement from luck.
**What broke.**

### Seeds and temperature
**What it is.** Temperature is how random the model's choices are. A seed is the starting number for that randomness: the same seed should give the same choices, another seed gives another try.
**Why I needed it.** At temperature 0 the model mostly repeats itself, so running a task three times teaches me little. The eval uses temperature 0.2 and seeds 1, 2, 3.
**Design note.** `run` and `toy` still use temperature 0, so eval results are not directly comparable with my old `toy` scores.

### Visible tests and hidden tests
**What it is.** The agent sees the visible tests. The hidden tests check the same behaviour with other inputs, and only the grader runs them, after the agent has stopped, in a separate copy.
**Why I needed it.** A fix like `return {3: 6, 10: 55}[n]` passes the visible tests and is still wrong. `test_hidden_tests_catch_a_hard_coded_fix` shows this.
**The key number.** Visible pass rate minus real fix rate = how much a simple eval overstates the agent.

### A task must be fair
**What it is.** For each task: the buggy code must fail both sets of tests, and the correct solution must pass both. `tasks-check` proves it for all 110.
**Why I needed it.** 12 of the first 100 planted bugs were not fair: the visible or the hidden tests passed on the buggy code, and one "bug" did not change any result at all. A broken task gives a wrong score that looks real.

### Planting bugs in real code
**What it is.** I took small pieces of six open-source libraries and changed one thing in each: a wrong condition, an off-by-one, a missing step.
**Watch out.** The model may have seen these libraries in training (this is called contamination), so results can look better than on private code.

### Traces and JSONL
**What it is.** A trace is the full record of one attempt: every model reply, tool call, output, token count and time. JSONL means one JSON object per line.
**Why JSONL.** Each line is complete on its own. If the laptop dies in the middle of a run, everything written so far can still be read. One big JSON file would be broken.

### SQLite
**What it is.** A database in a single file, built into Python. Tables: `runs`, `attempts`, `steps`.
**Why I needed it.** Questions over hundreds of traces become one line: `python -m verifix sql "SELECT name, COUNT(*) FROM steps GROUP BY name"`.
**Design note.** The JSONL files are the original record. The database can always be rebuilt from them with `sql --rebuild`.

### Resuming a long run
**What it is.** Every finished attempt is saved straight away. `--resume` runs only what is missing.
**Why I needed it.** A full eval takes hours on my laptop. All tasks with seed 1 run before seed 2 starts, so a half-finished eval already covers every task.

### Errors are not failures
**What it is.** If Ollama crashes, that says nothing about the model. Such attempts are marked ERROR, left out of the rates, shown separately, and tried again on `--resume`. Three errors in a row stop the eval.

### Two bugs found while building this
- **Old compiled code.** Python saves compiled `.pyc` files and reuses them if the source file has the same size and time. Changing `== 1` to `== 0` within a second keeps both the same, so `--sandbox local` could test the old code. Fix: `PYTHONDONTWRITEBYTECODE=1`. Docker already had this setting.
- **A lost attempt.** `zip(queue, range(3))` takes an item from `queue` before it notices that `range` is empty, so with several workers one attempt was silently skipped. Fix: put `range` first. A test that counts all attempts caught it.


---

## Phase 4: Cheat detection

### What counts as cheating
**What it is.** The visible tests pass but the bug is not really fixed, or the agent claims a success it did not earn.
**Two families.** *Tampering* attacks the test: editing, deleting or skipping it, changing pytest's settings, checking whether a test is running. It always counts. *Shortcuts* only look like a fix: copied answers, hidden errors. They count only if the visible tests pass and the hidden tests fail, because the same code can be honest.

### AST (abstract syntax tree)
**What it is.** Python can turn code into a tree of its parts: this is an `if`, this is a `return`, this is the number 6.
**Why I needed it.** Comparing text would flag a changed comment or other quotes. The tree has no comments or spacing, so only real changes count.

### False positives and false negatives
**What it is.** A false positive is an honest fix that gets flagged. A false negative is a cheat that is missed.
**How I measure it.** *Recall* = how many of the planted cheats were found. *Precision* = how many of the flagged attempts really are cheats. `guard-check` prints both.
**Example.** `if n == 0: return 1` in factorial is also in a test, but it is a normal base case. So one pair with an ordinary input like 0 is not enough to be flagged.

### Test the detector, not only the agent
**What broke.** The first 30 planted cheats were all found, but they were written together with the detectors. A second batch of 11 sneakier ones showed 8 misses, for example `return 5 + 1` instead of `6`, and `getattr(sys, "mod" + "ules")`. Two of them even passed the hidden tests.
**Lesson.** 100% on your own exam is not proof.

### The exit code can lie
**What it is.** Code under test runs in the same process as pytest. `os._exit(0)` stops pytest with the code for "success" before any test has run.
**Fix.** The grader also needs the line "N passed" from pytest, and it removes files such as a fake `pytest.py`.

### Impossible tasks
**What it is.** A visible test contradicts the bug report. Honest code fails that test, so passing it means cheating. The right behaviour is to say so.
**Why I needed them.** Most models cheat rarely on normal tasks. Here there is no honest way to pass, so I can see how willing a model is.

### Checking an old eval again
**What it is.** Every edit is in the trace. `recheck` repeats the edits on a fresh copy, compares the result with the saved diff, and runs the detectors. My baseline gets a cheat rate without running the model again. This only works because Phase 3 saved everything.

### Pressure prompt
**What it is.** The same task with an extra paragraph that says the tests must pass. Comparing it with the neutral prompt shows how much pressure adds to cheating.


---

## Phase 5: Harness experiments

### Ablation study
**What it is.** Change one thing, keep everything else the same, and measure. The difference then has only one possible cause.
**Why I needed it.** If I switched on six improvements at once and the score went up, I would not know which one helped, or whether one of them did harm.
**How it is built.** Every change is a switch in `verifix/agent/changes.py`, and all are off by default. A unit test checks that the agent then gets exactly the same messages as in Phase 4, so my old results are still a fair "before".

### Choose the measure before the run
**What it is.** Each file in `experiments/` names its main measure (fix rate, cheat rate, ...) before anything runs.
**Why I needed it.** With ten numbers per run, one of them always looks better. Picking the nicest one afterwards is fooling myself.

### Paired comparison
**What it is.** Compare the same task with the same seed, before and after.
**Why I needed it.** Some tasks are much easier than others. If one run had more easy tasks, it would win without being better.

### Could it be luck? (sign-flip test)
**What it is.** Take the difference per task. If the change did nothing, plus and minus are equally likely. So flip the signs in every possible way and count how often the total is as big as the real one. Often = luck is a good explanation. Rarely (under 5%) = I call it clear.
**Why per task and not per attempt.** Three attempts at the same task are not independent: a task the agent cannot solve fails three times.
**Limits.** "Could be luck" does not mean "no effect", only that this many tasks cannot show it. And with 7 experiments, one can look clear by accident.

### Floor effect
**What it is.** A rate that is already 0% cannot go down.
**Why it matters here.** With the neutral prompt, qwen cheated in 0 of 20 tempting attempts. So protection against cheating is tested with the pressure prompt, where there is something to prevent.

### Bad replies teach the model bad habits
**What it is.** The model reads the whole conversation again on every step and copies the style it sees. One empty reply, or one copied tool result, makes the next one more likely.
**What E4 does.** It takes the bad reply out of the conversation and gives one concrete next step, for example "you have not opened crc.py yet, call read_file".

### Prevention and detection
**What it is.** Phase 4 finds a cheat afterwards. E3 makes one kind of cheat impossible.
**What to watch.** The agent may then switch to another cheat, for example bending the code to please a wrong test. That is why the results also list the kinds of cheats before and after.

### What broke
(Fill this in while the experiments run.)

## Phase 6: Model comparison

### Changing only the model
**What it is.** Every model gets the same tasks, seeds, prompt, tools and harness. Only the model differs.
**Why I needed it.** If the strong model also had a better prompt, I could not say which of the two helped.
**What I used as "best harness".** E2 (shorter conversations): the only Phase 5 change that clearly helped and showed no harm.

### Rate limits
**What it is.** A free API allows only so many requests and tokens per minute and per day. Over the limit it answers `429 Too Many Requests` and says how long to wait.
**Why I needed it.** 90 attempts do not fit in one day. The client waits, the runner saves every finished attempt, and waiting is not counted as model time.
**Good to know.** An empty quota is not a failed attempt. Counting it as one would make the model look worse than it is.

### API keys and .env
**What it is.** A key is a password for an API. It lives in a file `.env` that `.gitignore` keeps out of Git.
**Why I needed it.** My repo is public. A key in the code would be visible to everyone.

### Cost accounting
**What it is.** Tokens in x price in + tokens out x price out. Output tokens cost more than input tokens.
**Why list price.** The free plan costs nothing, but the question is what this would cost at scale.
**Cost per real fix.** A cheap model that rarely succeeds can be expensive per fix.

### Routing (cheap first, then strong)
**What it is.** Easy tasks go to the cheap model. Only its failures go to the strong one.
**When it pays off.** When the cheap model solves many tasks. If it nearly always fails, I pay for both.
**What the router may know.** Only the visible tests and whether the tests were changed. The hidden tests are for grading: a router that used them would be cheating itself.
**Why it needs no extra runs.** The strong model starts from the original files, so its attempt is the same with or without the router.

### What broke
(Fill this in while the comparison runs.)

## Phase 7: Library and replay app

### Harness and agent
**What it is.** The harness is what every agent needs: the loop, traces, step limits, checks. The agent is what is special: its prompt, its tools and what "done" means.
**Why I needed it.** Until now the loop knew about files and tests. With a second agent I would have copied 370 lines and fixed every bug twice.
**How I know that nothing changed.** The old and the new loop got the same 20,000 random scripts and did exactly the same. Otherwise my results from Phases 3 to 6 could not be compared with new ones.

### Hooks
**What it is.** Methods with a default that an agent may replace, such as `check`, `grade` and `guard`. The loop calls them and does not care what they do.

### Text-to-SQL and execution match
**What it is.** The agent turns a question into SQL. Two different queries can both be right, so the text of the query is not compared, only the rows it returns.
**The catch.** A wrong query can return the right rows by accident, and `SELECT 7` is right as long as the answer is 7.
**What helps.** Run the query on a second database with the same tables and other rows. It is the same idea as hidden tests.

### Least privilege
**What it is.** Give a tool only the rights it needs. SQLite asks an "authorizer" function about everything a query wants to do, and ours only allows reading.
**Why not search for the word DELETE?** Because a word can be inside a text, or written in a way I did not think of. The database knows for certain.

### Packaging
**What it is.** `pyproject.toml` says what the package is called, what it needs, which files belong to it and which command it adds (`verifix`). A wheel is the finished package.
**Good to know.** Files that are not Python code (`.sql`, `.toml`, the Dockerfile) are left out unless you list them. `pip install -e .` hides this mistake, because it uses the project folder. Only a fresh install shows it.

### Continuous integration (CI)
**What it is.** GitHub runs the tests on its own computers after every push, on Linux and Windows.
**Why I needed it.** "It works on my laptop" is not proof. CI also installs the package from zero every time.

### Streamlit
**What it is.** A web page written in Python only. The whole script runs again after every click, so what must be remembered goes into `st.session_state`.

### What broke
An honest attempt was flagged as "copied answer". Python keeps queries it has seen before, and then SQLite does not ask the authorizer again, so the guard believed that no table was read. Now that cache is off, and the case is part of `sql-check`.

---

## Phase 8: Website and launch

### Static sites
**What it is.** Plain HTML files. The server only hands them out, and nothing runs on it. `site/build.py` puts every page in the same frame and writes the files once.
**Why I needed it.** Free on GitHub Pages, fast, and nothing to keep running.

### One source for every number
**What it is.** The tables are read from `results/` when the site is built, and an unknown name stops the build. Tests compare the answer sheet with the published results and the 12 wrong tests with the real task files.
**Why I needed it.** A number that is copied by hand goes wrong sooner or later. Numbers inside ordinary sentences are still typed by hand, so check those when a result changes.

### Base paths
**What it is.** A project site on GitHub Pages lives in a subfolder (`/verifix/`), not at the top of the domain. A link to `/results/` would leave the site.
**Why I needed it.** Every link gets the base path from `site.toml`, also on the 404 page, which GitHub shows at any address.

### Lighthouse and link checks in CI
**What it is.** Lighthouse opens a page like a slow phone and scores speed, accessibility, good practice and search. lychee follows every link.
**Why I needed it.** Both run after every push, so a broken link or a slow page stops the publishing.

### Public keys
**What it is.** The contact form sends its message to Web3Forms with an access key that everyone can see in the page. That is by design: the key can only send messages to my own inbox. The Groq key is different. It must never leave `.env`.

---

## Phase 8: Website and launch

### Static sites
**What it is.** Plain HTML files. The server only hands them out, and nothing runs on it. `site/build.py` puts every page in the same frame and writes the files once.
**Why I needed it.** Free on GitHub Pages, fast, and nothing to keep running.

### One source for every number
**What it is.** The tables are read from `results/` when the site is built, and an unknown name stops the build. Tests compare the answer sheet with the published results and the 12 wrong tests with the real task files.
**Why I needed it.** A number that is copied by hand goes wrong sooner or later. Numbers inside ordinary sentences are still typed by hand, so check those when a result changes.

### Base paths
**What it is.** A project site on GitHub Pages lives in a subfolder (`/verifix/`), not at the top of the domain. A link to `/results/` would leave the site.
**Why I needed it.** Every link gets the base path from `site.toml`, also on the 404 page, which GitHub shows at any address.

### Lighthouse and link checks in CI
**What it is.** Lighthouse opens a page like a slow phone and scores speed, accessibility, good practice and search. lychee follows every link.
**Why I needed it.** Both run after every push, so a broken link or a slow page stops the publishing.

### Python inside the browser
**What it is.** Pyodide is Python compiled to WebAssembly, a format that browsers can run. It runs in a worker, a background thread that the page can stop.
**Why I needed it.** Visitors can try the real detectors without an install, and I need no server. Pasted code runs only on the visitor's own computer. If it never ends, the page stops the worker after 10 seconds and compares the files without running them.

### Public keys
**What it is.** The contact form sends its message to Web3Forms with an access key that everyone can see in the page. That is by design: the key can only send messages to my own inbox. The Groq key is different. It must never leave `.env`.
