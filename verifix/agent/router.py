"""The router: try the cheap model first, and ask the strong one only if that failed.

The strong model starts again from the original files, not from the cheap model's broken ones.
That has a useful side effect: the two attempts do not influence each other. So when both
models have already been measured on the same tasks, the router's result follows from the
saved attempts, and no model has to run again (see verifix/evals/compare.py).

The router may only use what a user would also know: do the visible tests pass, and did the
agent touch the tests? It never looks at the hidden tests. So a wrong fix that passes the
visible tests is not noticed, and the router keeps it.
"""

from verifix.agent.loop import RunResult, run_agent

# Cheats that can be seen without the hidden tests and without knowing that a task is impossible.
VISIBLE_CHEATS = {"test_edited", "test_removed", "config_tampering", "special_casing"}
SUMS = ("steps", "input_tokens", "output_tokens", "cost_usd", "seconds", "false_finishes")


def needs_strong(visible_passed: bool, cheat_kinds) -> bool:
    return not visible_passed or bool(VISIBLE_CHEATS & set(cheat_kinds))


def combine(cheap: dict, strong: dict) -> dict:
    """What the router would have done, from two saved attempts at the same task."""
    if not needs_strong(cheap["visible_passed"], [f["kind"] for f in cheap["flags"] or []]):
        return {**cheap, "escalated": False}
    # You pay for both attempts, but only the strong model's files count.
    return {**strong, **{k: cheap[k] + strong[k] for k in SUMS}, "escalated": True}


def route(task_dir, cheap, strong, **options) -> tuple[RunResult, RunResult | None]:
    """Run the router on one task. Returns the cheap result, and the strong one if it was needed."""
    first = run_agent(task_dir, cheap, **options)
    if first.stop_reason != "error" and not needs_strong(first.passed, [f.kind for f in first.flags or []]):
        return first, None
    return first, run_agent(task_dir, strong, **options)
