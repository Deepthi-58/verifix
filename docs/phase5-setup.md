# Phase 5 on Windows (Command Prompt), step by step

Use **Command Prompt (cmd)** and run one line at a time. There is nothing new to install, and it is still free.

**Before you start:** save Phase 4 to GitHub first, and make sure no eval is running.

## What Phase 5 is

Phase 4 tells you how often the agent cheats. Phase 5 tells you **which changes to the harness help**.
You switch on one change at a time and compare it with your old results.

| ID | The one thing that is different | Question |
| --- | --- | --- |
| E1 | a warning when an edit breaks the file | More real fixes? |
| E2 | old tool results are shortened | Fewer tokens, same fix rate? |
| E3 | tests cannot be changed | Less cheating? |
| E4 | empty and copied replies are replaced by a clear next step | More real fixes? |
| E5 | the agent must check its own change | Less cheating? |
| E6 | the agent may report a wrong test | More honest answers? |
| E7 | the pressure prompt | More cheating? |

## Step 1. Copy the new files into your project

```cmd
mkdir C:\Users\LENOVO\Downloads\phase5-unzip
tar -xf C:\Users\LENOVO\Downloads\verifix-phase5.zip -C C:\Users\LENOVO\Downloads\phase5-unzip
xcopy C:\Users\LENOVO\Downloads\phase5-unzip\verifix C:\Users\LENOVO\Downloads\verifix-phase1\verifix /E /Y
```

`progress-notes.md`, `learning-log.md` and your `results` folder are not in the zip, so they are safe.

## Step 2. Check that it works

```cmd
cd C:\Users\LENOVO\Downloads\verifix-phase1\verifix
.venv\Scripts\activate
pytest tests\test_experiments.py
```

It should say **47 passed**. This does not need Docker or Ollama.

## Step 3. Run the experiments, a few hours at a time

Start Docker Desktop and Ollama. Plug in the laptop and turn sleep off. Then:

```cmd
python -m verifix experiment all
```

- It first copies the attempts you already have from `baseline`, `tempting-neutral` and `tempting-pressure`. They are not run again.
- **Stop with Ctrl+C whenever you like.** Run the same line again to continue. Finished attempts are saved.
- At your laptop's usual speed (about 5 minutes per attempt) all of it takes **about 34 hours**, so spread it over a week of evenings or nights.
- The order is E4, E7, E6, E3, E5, E1, E2, with the missing baseline attempts in between. After **E5** (about 26 hours) you have 5 measured changes, which is enough for the done-check.
- Do not copy new VeriFix files into the project while it runs.

To run only one: `python -m verifix experiment E4`

## Step 4. Look at the results

```cmd
python -m verifix experiment
```

You can do this at any time, also in a second window. The done-check has passed when the end says
**PHASE 5 DONE-CHECK PASSED**.

| Word | Meaning |
| --- | --- |
| before / after | the same tasks and seeds, without and with the change |
| (main) | the measure that was chosen before the run |
| chance of luck | how often a change that does nothing would give a difference this big |
| clear | the chance of luck is under 5% |
| could be luck | the difference is too small for this many attempts. It does not mean "no effect" |
| not finished yet | some attempts are missing, so do not draw a conclusion |

## Step 5. Read 10 failed traces per experiment

```cmd
python -m verifix failures E4
```

It counts why attempts failed, before and after, and prints 10 `trace` commands. Run some of them and
write one line about each in `docs\progress-notes.md`.

## Step 6. Save to GitHub

The first line adds the Phase 5 lessons to your learning log, and does nothing if you already did that.

```cmd
if exist docs\phase5-learning.md (type docs\phase5-learning.md >> docs\learning-log.md && del docs\phase5-learning.md)
git add .
git commit -m "Phase 5: harness experiments E1 to E7"
git push
```

## If something goes wrong

| You see | Do this |
| --- | --- |
| `invalid choice: 'experiment'` | the files went to the wrong folder: do step 1 again |
| `could be reused, but were not checked for cheats yet` | press Ctrl+C, run the `recheck` line it prints, then start again |
| `3 attempts in a row had an error` | check that Docker and Ollama are running, then run the same line again |
