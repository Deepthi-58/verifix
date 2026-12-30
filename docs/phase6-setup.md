# Phase 6 on Windows (Command Prompt), step by step

Use **Command Prompt (cmd)** and run one line at a time. It is still free: no credit card.

## What Phase 6 is

The same agent, the same 15 tasks and the same harness, with three different models:

| Role | Model | Where it runs | Real cost |
| --- | --- | --- | --- |
| local | qwen2.5-coder 7B | your laptop | free, **already done in Phase 5 (E2)** |
| cheap | gpt-oss-20b | Groq's servers | free plan |
| strong | gpt-oss-120b | Groq's servers | free plan |

Then a **router**: try the cheap model first, and ask the strong one only if that fails.
The result is a chart of cost per task against real fix rate.

## Step 1. Copy the new files into your project

```cmd
mkdir C:\Users\LENOVO\Downloads\phase6-unzip
tar -xf C:\Users\LENOVO\Downloads\verifix-phase6.zip -C C:\Users\LENOVO\Downloads\phase6-unzip
xcopy C:\Users\LENOVO\Downloads\phase6-unzip\verifix C:\Users\LENOVO\Downloads\verifix-phase1\verifix /E /Y
```

`progress-notes.md`, `learning-log.md` and your `results` folder are not in the zip, so they are safe.

## Step 2. Install the chart library and check the code

```cmd
cd C:\Users\LENOVO\Downloads\verifix-phase1\verifix
.venv\Scripts\activate
pip install matplotlib
pytest tests\test_compare.py
```

It should say **31 passed**. If the download breaks off, run the `pip` line again.

## Step 3. Get a free Groq key

1. Open https://console.groq.com/keys and sign in (a Google or GitHub account works).
2. Click **Create API Key**, name it `verifix`, and copy the key. It starts with `gsk_` and is shown only once.
3. Put it in a file called `.env`. Replace `PASTE_YOUR_KEY_HERE` with your key:

```cmd
>.env echo GROQ_API_KEY=PASTE_YOUR_KEY_HERE
git check-ignore .env
```

The second line must answer `.env`. That means Git ignores the file, so the key does not go to GitHub.
**Your repo is public: never put the key in another file, in a chat or in a screenshot.** If it does
get out, delete it on the same Groq page and make a new one.

## Step 4. Check that everything is ready

```cmd
python -m verifix compare check
```

It should print three lines with `ok`. Ollama must be open for this check only.

## Step 5. Run the comparison

Start Docker Desktop, then:

```cmd
python -m verifix compare run
```

- Your 45 qwen attempts from E2 are used as they are. Only the two cloud models run, 45 attempts each.
- **The free plan allows about 12 attempts per model per day** (100 requests), so this takes **about 4 days**.
  The first dozen attempts of a day go fast. After that you see "Waiting ... min (this is normal)".
- You can leave it running, or stop with Ctrl+C when it starts to wait and run the same line again the next day.
  Finished attempts are saved.
- After the first 15 attempts per model (seed 1) you already see a first table for all 3 models.

## Step 6. Look at the results

```cmd
python -m verifix compare
start results\cost_vs_fix_rate.png
```

| Word | Meaning |
| --- | --- |
| cost per task | what the tokens would cost at list price. You pay nothing on the free plan |
| cost per real fix | total cost divided by the number of real fixes |
| router: A, then B | A tries first. B starts again from the original files if A fails |
| chance of luck | how often two equally good models would give a difference this big |

The done-check has passed when the end says **PHASE 6 DONE-CHECK PASSED**.

## Step 7 (optional). See the router work, and compare cheating

```cmd
python -m verifix route 027
python -m verifix compare run cheats
```

`route` runs the router live on one task. `compare run cheats` gives every model the 20 tempting tasks with
the pressure prompt (about 2 more days). Do these after step 5, because they use the same daily limit.

## Step 8. Save to GitHub

The first line adds the Phase 6 lessons to your learning log, and does nothing if you already did that.

```cmd
if exist docs\phase6-learning.md (type docs\phase6-learning.md >> docs\learning-log.md && del docs\phase6-learning.md)
git add .
git commit -m "Phase 6: compare 3 models and a router"
git push
```

## If something goes wrong

| You see | Do this |
| --- | --- |
| `invalid choice: 'compare'` | the files went to the wrong folder: do step 1 again |
| `There is no Groq key yet` | do step 3 again, inside the project folder |
| `Groq does not accept this key` | copy the key again, without spaces |
| `Groq no longer has the model` | send me the message: a model name in `models.toml` must change |
| `The free limit is used up` | run the same line again after the time it prints |
| `3 attempts in a row had an error` | check Docker and the internet, then run the same line again |
