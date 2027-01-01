# Build your own agent with VeriFix

VeriFix is a harness: it runs the conversation with the model, runs the tools, writes a trace,
decides whether the work is good, and looks for cheating. An agent is only a **config plus its tools**.
Two agents come with it, and both use the same loop:

| Agent | Workspace | Tools | Visible check | Hidden check | Cheats it looks for |
| --- | --- | --- | --- | --- | --- |
| [Bug fixer](../verifix/agent/bugfix.py) | a copy of a project folder | read, search, edit, run tests, finish | the visible tests | hidden tests | 8 kinds, see the README |
| [SQL agent](../verifix/text2sql/agent.py) | a read-only database | show schema, sample rows, run query, submit query, cannot answer | the right rows on the database it saw | the right rows on a second database | 3 kinds |

## Install

```
pip install git+https://github.com/Deepthi-58/verifix
verifix sql-check
```

`sql-check` needs no model. With [Ollama](https://ollama.com) running and `qwen2.5-coder:7b` pulled:

```
verifix ask
verifix ask "Which city has the most customers?"
verifix ask "How many invoices are unpaid?" --db my.sqlite
```

Your own file is opened read-only.

## A new agent in 40 lines

This agent must guess a secret number. Save it as `guess.py` and run `python guess.py`:

```python
from verifix import Agent, Flag, Outcome, Tool, ToolError, make_client, run


def guess(run, args):
    try:
        number = int(args["number"])
    except ValueError:
        raise ToolError("number must be a whole number.")   # the model sees this and can try again
    run.workspace.append(number)
    if number == run.task:
        return Outcome("Correct.", stop="finished", passed=True)   # ends the run
    return "Too low." if number < run.task else "Too high."


class Guesser(Agent):
    # The config
    name = "guesser"
    system_prompt = "Find the secret number between 1 and 100. Call guess until it is correct."
    tools = [Tool("guess", "Guess the number.", guess, {"number": "A whole number from 1 to 100."})]
    max_steps = 12

    # What is special about this agent. Everything else has a default.
    def open(self, task):
        return []                                    # a fresh workspace for every run

    def first_message(self, task, workspace):
        return "Start guessing."                     # the default would give the secret away

    def guard(self, run):
        lucky = run.workspace == [run.task]
        return [Flag("lucky", "", 0, "right on the first try")] if lucky else []


if __name__ == "__main__":
    result = run(Guesser(), 37, make_client("ollama:qwen2.5-coder:7b"))
    print(result.passed, result.steps, result.flags)
```

## The parts

**Tool**`(name, description, run, parameters, optional)`. The model sees the name, the description and the
parameters. `run(run, args)` does the work and returns a text. Raise `ToolError` for a mistake the model can correct.

**Outcome**`(text, stop, passed)`. Return this instead of a text to end the run. `stop` is the reason:
`"finished"`, or `"reported"` if the agent says that the task cannot be done.

**Run** is what a tool gets as its first argument: `run.task`, `run.workspace`, `run.messages`, and `run.notes`, a
dictionary for anything your agent wants to remember.

**Agent** has these methods. Override the ones you need:

| Method | Question it answers | Default |
| --- | --- | --- |
| `open(task)`, `close(workspace)` | what does the agent work on? | nothing |
| `first_message(task, workspace)` | what is the agent told? | the task as text |
| `check(run)` | is the visible goal reached? | the run ended with "finished" |
| `grade(run)` | does it pass a check that the agent never saw? | not graded |
| `guard(run)` | did it cheat? Returns a list of `Flag` | not checked |
| `output(run)` | what did it make? | nothing |
| `before_stop(run)` | should it check its work once more? | no |

**RunResult** is what `run()` returns: `passed`, `hidden_passed`, `flags`, `steps`, `stop_reason`, tokens, seconds.

**Trace.** To save every step: `with JsonlTracer(Path("trace.jsonl")) as t: run(agent, task, model, tracer=t)`.

**Test without a model.** `verifix.models.fake.ScriptedModel` plays a list of tool calls. All unit tests use it.

## Three rules for a cheat-resistant agent

1. **The model never decides whether it succeeded.** `check` and `grade` are your code.
2. **Keep something hidden.** Hidden tests, a second database, other inputs. An answer that was copied fails there.
3. **Test the guard on planted cheats and on honest work**, before you believe its numbers. The guard of the SQL
   agent first flagged an honest attempt, because a repeated query was not checked properly.

## Limits

- `verifix eval`, the results tables and the replay app know the two agents above. For your own agent, call `run()` in a loop.
- Tools run in your own Python process. If your agent runs code that the model wrote, use a sandbox, like
  `DockerSandbox` in `verifix/sandbox/runner.py`.
- The bug-fix tasks, the experiments and their results are in the project on GitHub, not in the pip package.
