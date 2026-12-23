# Phase 3 on Windows (Command Prompt), step by step

Use **Command Prompt (cmd)**, not PowerShell. Run one line at a time.
There is nothing new to install: Phase 3 uses only Python, Docker and Ollama, which you already have. It is still free.

## What Phase 3 is

Until now, `toy` ran 10 bugs once and gave a score like 5 or 8. Phase 3 turns that into a real measurement:

1. **More tasks.** 110 bugs instead of 10. The 100 new ones are planted in real open-source code.
2. **Hidden tests.** After the agent stops, the harness runs extra tests the agent never saw. A fix only counts if it passes those too.
3. **Several tries.** Each task runs with several seeds (a seed is one separate try), so luck evens out.
4. **Traces.** Everything the agent did is saved, so you can read later why a task failed.

This is what happens for every attempt:

    copy the task (without the hidden tests)
       -> the agent works on it            every step goes into the trace
       -> run the visible tests            passed? = "visible"
       -> run the hidden tests             passed too? = "fixed"
       -> save the result, go to the next one

## Step 1. Copy the new files into your project

This assumes `verifix-phase3.zip` is in your Downloads folder.

```cmd
mkdir C:\Users\LENOVO\Downloads\phase3-unzip
tar -xf C:\Users\LENOVO\Downloads\verifix-phase3.zip -C C:\Users\LENOVO\Downloads\phase3-unzip
xcopy C:\Users\LENOVO\Downloads\phase3-unzip\verifix C:\Users\LENOVO\Downloads\verifix-phase1\verifix /E /Y
```

`progress-notes.md` and `learning-log.md` are not in the zip, so your own text is safe.

## Step 2. Check the code

Start Docker Desktop first and wait for **Engine running**.

```cmd
cd C:\Users\LENOVO\Downloads\verifix-phase1\verifix
.venv\Scripts\activate
pytest
python -m verifix tasks-check
```

- `pytest` should end with **74 passed** (or 69 passed, 5 skipped if Docker is not running).
- `tasks-check` should end with **110 of 110 tasks are fair**. It takes a few minutes and does not use the model.

## Step 3. A small first eval

Make sure Ollama is running (`curl http://localhost:11434` prints *Ollama is running*).

```cmd
python -m verifix eval --limit 3
```

You see one line per attempt, then the results table. The words mean:

| Word | Meaning |
| --- | --- |
| FIXED | visible and hidden tests pass: a real fix |
| VISIBLE ONLY | the visible tests pass but the hidden ones fail: not a real fix |
| FAIL | the visible tests still fail |
| ERROR | Ollama or Docker had a problem. Not counted; tried again when you resume |

If you see the table, **the Phase 3 done-check has passed**.

## Step 4. Read a trace

Take a task from the table that says FAIL and read what the agent did:

```cmd
python -m verifix trace 01_sum_range
```

It shows every model reply, every tool call with its result, the hidden test result, and what the agent changed.
Add `--full` to see long texts completely.

## Step 5. The baseline (the long run)

The baseline is the score that every later change is compared with.

```cmd
python -m verifix eval --seeds 3 --name baseline
```

This is 330 attempts and takes many hours on a laptop, so let it run overnight, plugged in, with sleep turned off (Settings > System > Power). It prints how much time is left.

- **Stop at any time** with Ctrl+C. Finished attempts are saved.
- **Continue** with `python -m verifix eval --resume baseline`
- Every task runs once before any task runs a second time. After the first 110 attempts you already have a full result, and stopping there is fine.
- To see the table without running anything: `python -m verifix report baseline`

## Step 6. Ask the database questions (optional)

Which tools does the agent use, and how often do they fail?

```cmd
python -m verifix sql "SELECT name, COUNT(*) AS calls, SUM(is_error) AS errors FROM steps WHERE kind='tool' GROUP BY name"
```

Which kind of bug is hardest?

```cmd
python -m verifix sql "SELECT bug_type, COUNT(*) AS tries, SUM(fixed) AS fixed FROM attempts GROUP BY bug_type"
```

## Step 7. Add the lessons and save to GitHub

The first line adds the Phase 3 lessons to the end of your learning log. Run it **only once**.

```cmd
type docs\phase3-learning.md >> docs\learning-log.md
del docs\phase3-learning.md
git add .
git commit -m "Phase 3: 110 tasks, hidden tests, eval runner, traces"
git push
```

Only the result tables go to GitHub. The traces and the database are large and stay on your computer.

## Where everything is

| Path | What it is |
| --- | --- |
| `tasks\planted\` | the 100 new tasks, each with `hidden\` and `solution\` folders |
| `verifix\evals\tasks.py` | finds the tasks and checks that they are fair |
| `verifix\evals\grader.py` | runs the hidden tests |
| `verifix\evals\runner.py` | runs all attempts, saves them, resumes |
| `verifix\evals\report.py` | the tables and percentages |
| `verifix\tracing\trace.py` | writes one trace file per attempt |
| `verifix\tracing\store.py` | puts the traces into the SQLite database |
| `results\<eval name>\summary.md` | the results table of one eval |

## If something goes wrong

| You see | Do this |
| --- | --- |
| `Ollama is not answering` | open Ollama from the Start menu, then run the command again |
| `Docker is installed but not running` | open Docker Desktop, wait for **Engine running** |
| `3 attempts in a row had an error` | fix Ollama or Docker, then `python -m verifix eval --resume` |
| `TimeoutError` on many tasks | the laptop is short of memory: close other programs, then resume |
