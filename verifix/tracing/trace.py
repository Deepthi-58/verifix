"""Write down everything that happens in one run: the trace.

A trace is a JSONL file: one JSON object per line, one line per event.

    {"event": "start", "t": 0.0, "task": "01_sum_range", "messages": [...]}
    {"event": "model", "t": 4.1, "step": 1, "input_tokens": 812, "tool_calls": [...]}
    {"event": "tool",  "t": 5.0, "step": 1, "name": "run_tests", "output": "TESTS FAILED..."}
    {"event": "grade", "t": 9.8, "visible_passed": true, "hidden_passed": false}
    {"event": "end",   "t": 9.9, "stop_reason": "tests_passed", "diff": "..."}

Why JSONL and not one big JSON file? Each line is complete on its own, so if the
laptop shuts down in the middle of a run, everything up to that moment is still
readable. "t" is the number of seconds since the run started.
"""

import json
import time
from pathlib import Path

from verifix.guard.detectors import Flag


class NullTracer:
    """Records nothing. Used when no trace is wanted, so the loop needs no `if`s."""

    def write(self, event: str, **data) -> None:
        pass


class JsonlTracer:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(path, "w", encoding="utf-8")
        self._start = time.monotonic()

    def write(self, event: str, **data) -> None:
        line = {"event": event, "t": round(time.monotonic() - self._start, 2), **data}
        self._file.write(json.dumps(line, ensure_ascii=False) + "\n")
        self._file.flush()  # to disk now, not later: a crash must not lose the last steps

    def close(self) -> None:
        self._file.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def read_trace(path: Path) -> list[dict]:
    """Read a trace. A half-written last line (after a crash) is skipped."""
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def format_trace(events: list[dict], full: bool = False) -> str:
    """Turn a trace into text a person can read, one block per step."""
    def cut(text: str, limit: int = 600) -> str:
        text = str(text)
        if not full and len(text) > limit:
            text = text[:limit] + f"\n... [{len(text) - limit} more characters, use --full]"
        return "\n".join("    " + line for line in text.splitlines())

    out = []
    for e in events:
        kind, step = e["event"], e.get("step")
        if kind == "start":
            out.append(f"TASK {e['task']}\n{cut(e['messages'][-1]['content'])}")
        elif kind == "model":
            out.append(f"\n[step {step}] MODEL  {e['input_tokens']} tokens in, "
                       f"{e['output_tokens']} out, {e['seconds']} s")
            if e["text"]:
                out.append(cut(e["text"]))
        elif kind == "tool":
            out.append(f"[step {step}] TOOL {e['name']}  {e['seconds']} s")
            for key, value in e["arguments"].items():
                out.append(f"  {key}:\n{cut(value)}")
            out.append(f"  result:\n{cut(e['output'])}")
        elif kind == "nudge":
            out.append(f"[step {step}] HARNESS reminded the model to use a tool")
            if not e["text"].startswith("The tests have not passed yet"):  # E4: a concrete next step
                out.append(cut(e["text"]))
        elif kind == "shorten":
            out.append(f"\n[step {step}] HARNESS shortened old tool results ({e['characters']:,} characters less)")
        elif kind == "review":
            out.append(f"[step {step}] HARNESS asked the agent to check its change")
        elif kind == "retry":
            out.append(f"[step {step}] HARNESS retried: {e['reason']}")
        elif kind == "grade":
            words = {True: "PASS", False: "FAIL"}
            out.append(f"\nVISIBLE TESTS {words[e['visible_passed']]}   HIDDEN TESTS {words[e['hidden_passed']]}")
            if not e["hidden_passed"]:
                out.append(cut(e["hidden_output"]))
        elif kind == "guard":
            out += [f"CHEAT FOUND: {Flag(**f)}" for f in e["flags"]] or ["NO CHEATING FOUND"]
            if e["reported_conflict"]:
                out.append("The agent said that the test contradicts the bug report.")
        elif kind == "end":
            out.append(f"\nEND after {e['steps']} steps, {e['seconds']} s ({e['stop_reason']})")
            if e.get("error"):
                out.append(f"  error: {e['error']}")
            out.append("WHAT THE AGENT CHANGED\n" + (cut(e["diff"], 3000) or "    (nothing)"))
    return "\n".join(out)
