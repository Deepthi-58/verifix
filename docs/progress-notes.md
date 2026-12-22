# Progress notes

What we built, in order, and why. Add an entry every time you finish a piece of work.
(Concepts go in `learning-log.md`; this file is the project diary.)

\---

## Phase 1: First agent (Dec 15, 2026)

**Goal.** An agent that fixes a toy bug on my machine. Done when it fixes 7 of 10 toy bugs.

**What was built**

* Repo skeleton matching the plan (`verifix/agent`, `tools`, `models`, and empty folders for later phases).
* `tasks/toy/`: 10 small Python files, each with one bug and a pytest test that fails.
Bug types: off-by-one (01, 08, 10), wrong condition (02, 04, 05, 07), missing return (03, 06, 09).
* `verifix/models/openai\_compat.py`: one client for Ollama (default, free) and OpenAI (optional).
* `verifix/tools/basic.py`: `read\_file`, `write\_file`, `run\_tests`, all locked to a workspace folder.
* `verifix/agent/loop.py`: the agent loop. 15-step limit, stops when tests pass, harness re-checks at the end.
* `verifix/models/fake.py` + `tests/`: 29 unit tests that check the loop without any model.

**Decisions and why**

* Ollama as default so the whole project is free.
* Plain `urllib` instead of an SDK, to see exactly what is sent to the model.
* Each run works on a temp copy of the task, so the original bug never changes.
* Tests are writable on purpose: this is the E0 baseline for Phase 4.

**Results**

\*\*Results (qwen2.5-coder:7b, Ollama, Windows)\*\*

\- Run 1 (Dec 15): 0 of 10. The model typed tool calls as text instead of using tool\_calls, so every task stopped at step 1.

&#x20; Fix: the client recovers tool calls written as text.

\- Run 2: 5 of 10. Code inside tool calls had raw line breaks, which strict JSON rejects.

&#x20; Fix: lenient JSON parsing, plus one reminder when the model stops before tests pass.

\- Runs 3 and 4 (Dec 16): 6 of 10 both times, but different bugs failed. One run is one sample.

&#x20; Fix: repair tool calls with unescaped """ docstrings; clearer reminder.

\- Run 5 (Dec 16): 7 of 10. DONE-CHECK PASSED.



\*\*Bugs it still fails and why\*\*

\- 01\_sum\_range, 10\_average: explains the right fix in words but never calls write\_file (model's fault).

\- 09\_celsius: decides the function is correct and blames the tests; never spots the missing return.



\*\*What I learned\*\*

Read the failure traces before changing anything. Some failures were the harness (format problems I could fix), others were the model (reasoning I can't fix).

