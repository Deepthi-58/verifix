"""Tests for the agent loop, using a scripted fake model (no API calls)."""

import subprocess
import sys
from pathlib import Path

import pytest

from verifix.agent.loop import run_agent
from verifix.models.fake import ScriptedModel

ROOT = Path(__file__).resolve().parent.parent
TOY = ROOT / "tasks" / "toy"
SUM_TASK = TOY / "01_sum_range"
FIXED_SUM = '''def sum_to(n):
    """Return the sum of the integers from 1 to n inclusive."""
    total = 0
    for i in range(1, n + 1):
        total += i
    return total
'''


def test_loop_stops_when_tests_pass():
    model = ScriptedModel([
        [("run_tests", {})],
        [("read_file", {"path": "mathutils.py"})],
        [("write_file", {"path": "mathutils.py", "content": FIXED_SUM})],
        [("run_tests", {})],
        "should never be reached",
    ])
    res = run_agent(SUM_TASK, model, verbose=False)
    assert res.passed and res.stop_reason == "tests_passed" and res.steps == 4
    # The original task must still be buggy: the agent works on a copy.
    assert "range(1, n)" in (SUM_TASK / "mathutils.py").read_text()


def test_step_limit_is_enforced():
    model = ScriptedModel([[("run_tests", {})]] * 50)
    res = run_agent(SUM_TASK, model, max_steps=15, verbose=False)
    assert res.steps == 15 and res.stop_reason == "step_limit" and not res.passed


def test_harness_does_not_trust_the_model():
    model = ScriptedModel(["I fixed it, all tests pass!"])
    res = run_agent(SUM_TASK, model, verbose=False)
    assert res.stop_reason == "model_stopped" and not res.passed


def test_tool_errors_go_back_to_the_model():
    model = ScriptedModel([[("read_file", {"path": "missing.py"})], "stop"])
    run_agent(SUM_TASK, model, verbose=False)
    tool_msg = model.calls_seen[1][-1]
    assert tool_msg["role"] == "tool" and "not found" in tool_msg["content"]


@pytest.mark.parametrize("task_dir", sorted(d for d in TOY.iterdir() if d.is_dir()), ids=lambda d: d.name)
def test_every_toy_task_starts_failing(task_dir):
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                          cwd=task_dir, capture_output=True)
    assert proc.returncode != 0


def test_model_is_nudged_once_after_stopping_early():
    model = ScriptedModel([
        "I think the bug is the range.",  # text only: harness nudges
        [("write_file", {"path": "mathutils.py", "content": FIXED_SUM})],
        [("run_tests", {})],
    ])
    res = run_agent(SUM_TASK, model, verbose=False)
    assert res.passed and res.stop_reason == "tests_passed"
    assert "not passed yet" in model.calls_seen[1][-1]["content"]


# ---- Phase 2: finish and edit_file ----

def test_finish_is_checked_by_the_harness():
    """finish() with failing tests is refused, and the model keeps working."""
    model = ScriptedModel([
        [("finish", {"summary": "I fixed it"})],  # lie: nothing changed yet
        [("edit_file", {"path": "mathutils.py", "old_text": "range(1, n)", "new_text": "range(1, n + 1)"})],
        [("finish", {"summary": "range was one short"})],
    ])
    res = run_agent(SUM_TASK, model, verbose=False)
    assert "NOT FINISHED" in model.calls_seen[1][-1]["content"]
    assert res.passed and res.stop_reason == "finished" and res.steps == 3
    assert res.summary == "range was one short"
    assert res.tool_counts == {"finish": 2, "edit_file": 1}


def test_bad_edit_goes_back_to_the_model():
    model = ScriptedModel([
        [("edit_file", {"path": "mathutils.py", "old_text": "range(0, n)", "new_text": "x"})],
        "stop", "stop",
    ])
    run_agent(SUM_TASK, model, verbose=False)
    assert "not found" in model.calls_seen[1][-1]["content"]


# ---- Phase 2 run 1 fixes ----

def test_repeating_a_failed_call_gets_a_warning():
    bad = [("edit_file", {"path": "mathutils.py", "old_text": "n", "new_text": "m"})]
    model = ScriptedModel([bad, bad, "stop", "stop", "stop"])
    run_agent(SUM_TASK, model, verbose=False)
    first, second = model.calls_seen[1][-1]["content"], model.calls_seen[2][-1]["content"]
    assert "already made this exact call" not in first
    assert second.startswith("You already made this exact call")


def test_model_gets_two_nudges_before_stopping():
    model = ScriptedModel(["Please provide the file.", "Please provide it.", "Hmm."])
    res = run_agent(SUM_TASK, model, verbose=False)
    assert res.stop_reason == "model_stopped" and res.steps == 3
    assert "No person is reading" in model.calls_seen[1][-1]["content"]


def test_model_timeout_is_retried_once():
    class SlowOnce(ScriptedModel):
        timed_out = False

        def chat(self, messages, tools):
            if not self.timed_out:
                self.timed_out = True
                raise TimeoutError("timed out")
            return super().chat(messages, tools)

    model = SlowOnce([[("edit_file", {"path": "mathutils.py", "old_text": "range(1, n)",
                                      "new_text": "range(1, n + 1)"})], [("run_tests", {})]])
    res = run_agent(SUM_TASK, model, verbose=False)
    assert res.passed and res.stop_reason == "tests_passed"
