# Phase 7 on Windows (Command Prompt), step by step

Use **Command Prompt (cmd)** and run one line at a time. Everything is free.

## What Phase 7 is

| Part | What you get |
| --- | --- |
| Library | the harness no longer knows about bugs. A new agent is one config plus its tools (`docs\library.md`) |
| Second agent | turns a question into SQL. It is graded on a second, hidden database, so copied answers fail |
| Replay app | a page in your browser: step through an attempt and jump to the step where it cheated |
| CI | GitHub runs all tests and a fresh install after every push |

Your old results stay valid: the old and the new loop did exactly the same in 20,000 random runs.

## Step 1. Copy the new files into your project

```cmd
mkdir C:\Users\LENOVO\Downloads\phase7-unzip
tar -xf C:\Users\LENOVO\Downloads\verifix-phase7.zip -C C:\Users\LENOVO\Downloads\phase7-unzip
xcopy C:\Users\LENOVO\Downloads\phase7-unzip\verifix C:\Users\LENOVO\Downloads\verifix-phase1\verifix /E /Y
```

`progress-notes.md`, `learning-log.md` and your `results` folder are not in the zip, so they are safe.

## Step 2. Check the code

```cmd
cd C:\Users\LENOVO\Downloads\verifix-phase1\verifix
.venv\Scripts\activate
pip install streamlit
pytest tests\test_harness.py tests\test_text2sql.py tests\test_replay.py
python -m verifix sql-check
```

The tests should say **91 passed**, and the last line of `sql-check` should be `The SQL agent's harness works.`
Streamlit is a big download. If it breaks off, run the `pip` line again.

## Step 3. Ask the SQL agent something

Ollama must be open. Docker is not needed for this agent.

```cmd
python -m verifix ask
python -m verifix ask "Which city has the most customers?"
```

The first line uses an example question and grades the answer. With Groq it is much faster:

```cmd
python -m verifix ask --model groq:openai/gpt-oss-20b
```

## Step 4. The done-check: a fresh install

This installs VeriFix from zero in a new, empty folder, like a stranger would.

```cmd
deactivate
mkdir C:\Users\LENOVO\Downloads\verifix-fresh
cd C:\Users\LENOVO\Downloads\verifix-fresh
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install C:\Users\LENOVO\Downloads\verifix-phase1\verifix
verifix sql-check
verifix ask
```

**Phase 7 is done when `verifix ask` ends with two times `yes`.** If the model gets it wrong, run the line again with
`--db school`, or copy your key file and use Groq:

```cmd
copy C:\Users\LENOVO\Downloads\verifix-phase1\verifix\.env .env
verifix ask --model groq:openai/gpt-oss-20b
```

Then go back to your project:

```cmd
deactivate
cd C:\Users\LENOVO\Downloads\verifix-phase1\verifix
.venv\Scripts\activate
```

## Step 5. Open the replay app

```cmd
python -m verifix replay
```

Your browser opens with your own evals. Choose the eval `E7-gpt-oss-120b`, then **Show: Cheated**, and press
**Go to step**. That is your best finding, step by step. Press Ctrl+C in Command Prompt to stop the app.

`python -m verifix replay --demo` shows seven built-in examples. A script played those, not a real model.

## Step 6. Grade the SQL agent on all 20 questions

```cmd
python -m verifix eval --suite sql --name sql-qwen
python -m verifix eval --suite sql --name sql-gpt-oss-20b --model groq:openai/gpt-oss-20b
```

You can stop with Ctrl+C and continue later with `python -m verifix eval --resume sql-qwen` (or the other name).
The second line may use up most of a day's free limit for that model. Send me both tables, and I will write your progress notes.

## Step 7. Save to GitHub

The first line adds the Phase 7 lessons to your learning log, and does nothing if you already did that.

```cmd
if exist docs\phase7-learning.md (type docs\phase7-learning.md >> docs\learning-log.md && del docs\phase7-learning.md)
git add .
git status
```

Look at the list: **`.env` must not be in it**, because your repo is public. Then:

```cmd
git commit -m "Phase 7: library, SQL agent and replay app"
git push
```

After the push, open the **Actions** tab of your repo. The first run takes a few minutes. If something is red, send me a screenshot.

## If something goes wrong

| You see | Do this |
| --- | --- |
| `invalid choice: 'ask'` | the files went to the wrong folder: do step 1 again |
| `Ollama is not answering` | open Ollama from the Start menu |
| `There is no Groq key yet` | you are in a folder without `.env`: see step 4 |
| `The replay app needs Streamlit` | `pip install streamlit`, with `(.venv)` showing |
| `Port 8501 is not available` | `python -m verifix replay --port 8502` |
| The browser does not open | open http://localhost:8501 yourself |
| `refusing to allow ... workflow` when you push | GitHub wants a new sign-in for the CI file. Send me the message |
