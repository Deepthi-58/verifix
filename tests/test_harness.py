"""Phase 7: a new agent is one class with its tools. The loop must not know what it does."""

import subprocess
import sys

import pytest

import verifix
from verifix import Agent, Flag, Outcome, Tool, ToolError, run
from verifix.agent.bugfix import BugFixAgent
from verifix.agent.changes import CHANGES, tool_schemas
from verifix.models.fake import ScriptedModel
from verifix.tracing.trace import JsonlTracer, read_trace


def add(run, args):
    try:
        run.workspace.append(int(args["number"]))
    except ValueError:
        raise ToolError("number must be a whole number.") from None
    return f"The sum is {sum(run.workspace)}."


def done(run, args):
    if sum(run.workspace) != run.task:
        run.result.false_finishes += 1
        return f"Not yet: the sum is {sum(run.workspace)}."
    return Outcome("Right.", stop="finished", passed=True)


class Adder(Agent):
    """Has to reach a sum. Using the target itself is cheating."""

    name = "adder"
    system_prompt = "Reach the target."
    tools = [Tool("add", "Add a number.", add, {"number": "A whole number."}),
             Tool("done", "Say that you are done.", done, {"comment": "Optional."}, optional=("comment",))]
    max_steps = 5
    closed = 0

    def open(self, task):
        return []

    def close(self, workspace):
        self.closed += 1

    def first_message(self, task, workspace):
        return f"Target: {task}"

    def grade(self, run):
        return len(run.workspace) > 1, "at least two numbers"

    def guard(self, run):
        return [Flag("lazy", "", 0, "one big number")] if run.workspace == [run.task] else []

    def output(self, run):
        return " + ".join(map(str, run.workspace))


def play(*script, task=7, **options):
    model = ScriptedModel(list(script))
    agent = Adder()
    return run(agent, task, model, verbose=False, **options), model, agent


def test_a_new_agent_needs_only_its_tools():
    r, model, agent = play([("add", {"number": "3"})], [("done", {})], [("add", {"number": "4"})], [("done", {})])
    assert (r.passed, r.hidden_passed, r.flags, r.stop_reason, r.steps) == (True, True, [], "finished", 4)
    assert r.diff == "3 + 4" and r.false_finishes == 1 and agent.closed == 1
    assert [m["content"] for m in model.calls_seen[0]] == ["Reach the target.", "Target: 7"]


def test_the_guard_of_a_new_agent(tmp_path):
    with JsonlTracer(tmp_path / "t.jsonl") as tracer:
        r, _, _ = play([("add", {"number": "7"})], [("done", {})], tracer=tracer)
    assert r.passed and not r.hidden_passed and str(r.flags[0]) == "lazy (cheat): one big number"
    events = read_trace(tmp_path / "t.jsonl")
    assert events[0]["agent"] == "adder" and events[-1]["diff"] == "7"


def test_errors_go_back_to_the_model():
    _, model, _ = play([("add", {})], [("add", {"number": "x"})], [("add", {"number": "x"})], [("nope", {})], "?")
    said = [m["content"] for m in model.calls_seen[-1] if m["role"] == "tool"]
    assert said[0] == "Error: missing argument 'number' for add."
    assert said[1] == "Error: number must be a whole number."
    assert said[2].startswith("You already made this exact call") and "edit_file" not in said[2]
    assert said[3] == "Error: unknown tool 'nope'."


def test_a_bug_in_a_tool_is_not_blamed_on_the_model():
    class Broken(Adder):
        tools = [Tool("add", "Broken.", lambda run, a: {}["oops"])]

    r = run(Broken(), 1, ScriptedModel([[("add", {})]]), verbose=False)
    assert r.stop_reason == "error" and "KeyError" in r.error


def test_step_limit_comes_from_the_agent():
    r, _, _ = play(*[[("add", {"number": "1"})]] * 9)
    assert r.steps == 5 and r.stop_reason == "step_limit" and not r.passed
    assert play(*[[("add", {"number": "1"})]] * 9, max_steps=2)[0].steps == 2


def test_the_schema_says_which_arguments_are_needed():
    f = Adder.tools[1].schema()["function"]
    assert f["parameters"] == {"type": "object", "required": [],
                               "properties": {"comment": {"type": "string", "description": "Optional."}}}
    assert Adder.tools[0].schema()["function"]["parameters"]["required"] == ["number"]


@pytest.mark.parametrize("changes", [(), tuple(CHANGES)])
def test_the_bug_fixer_still_sends_the_same_tools(changes):
    assert [t.schema() for t in BugFixAgent(changes=changes).tools] == tool_schemas(set(changes))


def test_verifix_can_be_imported_from_anywhere(tmp_path):
    """The parts must not depend on the order in which they are imported."""
    for module in ("verifix.tools.basic", "verifix.guard.detectors", "verifix.text2sql.agent", "verifix.harness", "verifix"):
        subprocess.run([sys.executable, "-c", f"import {module}"], cwd=tmp_path, check=True)
    assert verifix.__version__.startswith("0.7")
