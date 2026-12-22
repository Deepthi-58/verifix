# Phase 2 setup on Windows (Command Prompt)

Every command below is for **Command Prompt (cmd)**, not PowerShell.

## Step 1. Copy the Phase 2 files into your project

1. Unzip `verifix-phase2.zip`. Inside is a `verifix` folder.
2. Copy everything inside it into `C:\Users\LENOVO\Downloads\verifix-phase1\verifix`, and say **Yes / Replace** when Windows asks.
   The zip does **not** contain `docs\progress-notes.md`, so your own notes are safe.

New files: `verifix\sandbox\runner.py`, `verifix\sandbox\Dockerfile`, `tests\test_sandbox.py`, `docs\phase2-setup.md`.
Changed files: `verifix\tools\basic.py`, `verifix\agent\loop.py`, `verifix\agent\prompts.py`, `verifix\__main__.py`, `verifix\models\openai_compat.py`, three test files, `README.md`, `docs\learning-log.md`, `.gitignore`.

## Step 2. Check the code works (no Docker needed yet)

```cmd
cd C:\Users\LENOVO\Downloads\verifix-phase1\verifix
.venv\Scripts\activate
pytest
```

What you should see, before Docker is set up: `41 passed, 5 skipped`. The 5 skipped tests are the Docker ones; they turn on by themselves once Docker works.

## Step 3. Install Docker Desktop (one time)

1. Download Docker Desktop for Windows: https://www.docker.com/products/docker-desktop/
2. Run the installer. Keep **"Use WSL 2 instead of Hyper-V"** ticked.
3. Restart the computer if it asks.
4. Open **Docker Desktop** from the Start menu. Accept the terms. You can skip signing in.
5. Wait until the bottom-left corner says **Engine running** (green).

If it complains about WSL, open cmd **as Administrator** and run:

```cmd
wsl --install
```

then restart and open Docker Desktop again.

Check Docker from your normal cmd window:

```cmd
docker run --rm hello-world
```

You should see `Hello from Docker!`. That message came from a tiny Linux container that started, printed, and was deleted.

## Step 4. Check the VeriFix sandbox

```cmd
python -m verifix sandbox-check
```

The first time, this builds the sandbox image (about 1 to 2 minutes, needs internet). You should end with:

```
[1/3] Docker is installed and running.
[2/3] Sandbox image verifix-sandbox:py311 is ready.
[3/3] Ran a test inside the container: passed. The sandbox works.
```

Now run the unit tests again. The Docker tests run this time:

```cmd
pytest
```

Expect `46 passed`.

## Step 5. Run the agent with the new tools, tests inside Docker

Make sure Ollama is running (as in Phase 1), then:

```cmd
python -m verifix run tasks\toy\01_sum_range
python -m verifix toy
```

Docker is now the default. The first line printed says `Sandbox: docker`. The results table has a new **tools used** column, for example `edit_filex1 finishx1 run_testsx2`, so you can see whether the model uses the new tools.

New stop reason: `finished` means the model called `finish` and the harness confirmed the tests pass.

Without Docker (for a quick comparison, or if Docker is closed):

```cmd
python -m verifix toy --sandbox local
```

## Step 6. Save it to GitHub

`verifix.egg-info` was committed by accident in Phase 1 (pip creates it). This removes it from git but keeps it on disk; `.gitignore` now ignores it.

```cmd
git rm -r --cached verifix.egg-info
git add .
git commit -m "Phase 2: edit_file, search_code, list_files, finish tools and Docker sandbox"
git push
```

## Step 7. Fill in your progress notes

Run `python -m verifix toy` two or three times (results vary run to run), then add to `docs\progress-notes.md`: the score for each run, which tasks failed, their stop reason, and which tools the model used. Compare with Phase 1's 7 of 10.

## If something goes wrong

| Message | What to do |
| --- | --- |
| `Docker is not installed` | Step 3. Or add `--sandbox local`. |
| `Docker is installed but not running` | Open Docker Desktop and wait for **Engine running**. |
| `docker build failed` | Check your internet, then run `python -m verifix sandbox-check` again. |
| `Tests timed out after 60 seconds` on every task | Docker Desktop may still be starting. Wait a minute and try again. |
| `docker: error during connect` | Docker Desktop is closed. Open it. |
