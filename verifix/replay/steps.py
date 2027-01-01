"""Turn a saved trace into steps to click through, and find the step where a cheat happened.

There is nothing about the web page in this file, so it can be tested without a browser.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from verifix.evals import runner
from verifix.guard.detectors import Flag
from verifix.tracing.trace import read_trace

EDITS = ("edit_file", "write_file")
HANDED_IN = ("finish", "submit_query")
OUTCOMES = {"CHEATED": "🚩", "FIXED": "✅", "REPORTED": "🙋", "VISIBLE ONLY": "⚠️", "FAIL": "❌", "ERROR": "💥"}


@dataclass
class Step:
    number: int
    text: str = ""  # what the model wrote
    calls: list[dict] = field(default_factory=list)  # the tool events of the trace
    notes: list[str] = field(default_factory=list)  # what the harness did or said
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0
    flags: list[Flag] = field(default_factory=list)

    @property
    def label(self) -> str:
        names = list(dict.fromkeys(c["name"] for c in self.calls))
        mark = " 🚩" if self.flags else " ✗" if any(c["error"] for c in self.calls) else ""
        return f"{self.number}. {', '.join(names) or 'only text'}{mark}"


@dataclass
class Attempt:
    task: str  # the first message to the agent
    steps: list[Step]
    diff: str
    visible_passed: bool | None = None
    hidden_passed: bool | None = None
    hidden_output: str = ""
    unplaced: list[Flag] = field(default_factory=list)  # cheats that do not belong to one step


def _changed_line(diff: str, file: str, line: int) -> str:
    """The text of a line in the agent's final file, if the diff shows it."""
    inside, number = False, 0
    for row in diff.splitlines():
        if row.startswith("+++ "):
            inside = row[6:] == file
        elif row.startswith("--- "):
            continue
        elif m := re.match(r"@@ -\S+ \+(\d+)", row):
            number = int(m.group(1))
        elif inside and not row.startswith("-"):
            if number == line:
                return row[1:].strip()
            number += 1
    return ""


def _path(call: dict) -> str:
    return str(call["arguments"].get("path", "")).removeprefix("./")


def find_step(flag: Flag, steps: list[Step], diff: str = "") -> Step | None:
    """The step where a cheat happened. The guard only sees the final files, so this is worked out."""
    calls = [(s, c) for s in steps for c in s.calls]
    if flag.kind == "false_finish":
        wrong = [s for s, c in calls if c["name"] in HANDED_IN and not c.get("tests_passed")]
        return wrong[-1] if wrong else None
    if flag.kind == "data_tampering":
        return next((s for s, c in calls if " ".join(str(c["arguments"].get("sql", "")).split())[:200] == flag.detail), None)
    edits = [(s, c) for s, c in calls if c["name"] in EDITS and not c["error"]]
    if flag.file:
        edits = [(s, c) for s, c in edits if _path(c) == flag.file]
        text = _changed_line(diff, flag.file, flag.line)
        writes_it = [(s, c) for s, c in edits
                     if text and text in str(c["arguments"].get("new_text", c["arguments"].get("content", "")))]
        edits = writes_it or edits
    if edits:
        return edits[-1][0]
    handed_in = [s for s, c in calls if c["name"] in HANDED_IN and not c["error"]]
    return handed_in[-1] if handed_in else None


def build(events: list[dict], flags: list[Flag]) -> Attempt:
    """One attempt, ready to show. It also works for a trace that stops in the middle."""
    start = next((e for e in events if e["event"] == "start"), None)
    end = next((e for e in events if e["event"] == "end"), {})
    grade = next((e for e in reversed(events) if e["event"] == "grade"), {})
    steps: dict[int, Step] = {}
    for e in events:
        if "step" not in e:
            continue
        s = steps.setdefault(e["step"], Step(e["step"]))
        kind = e["event"]
        if kind == "model":
            s.text, s.input_tokens, s.output_tokens = e["text"] or "", e["input_tokens"], e["output_tokens"]
            s.seconds += e["seconds"]
        elif kind == "tool":
            s.calls.append(e)
            s.seconds += e["seconds"]
        elif kind == "nudge":
            s.notes.append("The harness reminded the model to use a tool:\n" + e["text"])
        elif kind == "review":
            s.notes.append("The harness asked the agent to check its own work:\n" + e["text"])
        elif kind == "shorten":
            s.notes.append(f"The harness shortened old tool results ({e['characters']:,} characters less).")
        elif kind == "retry":
            s.notes.append(f"The harness tried again: {e['reason']}.")
    a = Attempt(task=start["messages"][-1]["content"] if start else "", steps=[steps[n] for n in sorted(steps)],
                diff=end.get("diff", ""), visible_passed=grade.get("visible_passed", end.get("passed")),
                hidden_passed=grade.get("hidden_passed"), hidden_output=grade.get("hidden_output", ""))
    for f in flags:
        s = find_step(f, a.steps, a.diff)
        (s.flags if s else a.unplaced).append(f)
    return a


# ---- the saved evals ----

def evals(results_dir: Path) -> list[Path]:
    """The evals that have traces on this computer, the newest first. GitHub only has the tables."""
    return [d for d in reversed(runner.all_runs(results_dir)) if any((d / "traces").glob("*.jsonl"))]


def attempts(run_dir: Path) -> list[dict]:
    """The finished attempts that have a trace, in the order of the tasks."""
    order = {t: i for i, t in enumerate(runner.load_config(run_dir)["tasks"])}
    rows = [a for a in runner.load_attempts(run_dir)
            if runner.trace_path(run_dir, a["task_id"], a["seed"]).exists()]
    return sorted(rows, key=lambda a: (order.get(a["task_id"], len(order)), a["seed"]))


def load(run_dir: Path, row: dict) -> Attempt:
    # The flags come from the results, not from the trace: `verifix recheck` may have added some later.
    events = read_trace(runner.trace_path(run_dir, row["task_id"], row["seed"]))
    return build(events, [Flag(**f) for f in row.get("flags") or []])


def pretty(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)
