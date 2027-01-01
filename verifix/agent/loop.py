"""Run the bug-fix agent on one task folder.

Until Phase 6 the whole agent loop was in this file. Phase 7 split it in two:
    verifix/harness/core.py   the loop. It works for every agent
    verifix/agent/bugfix.py   everything that is about fixing bugs
`run_agent` puts the two together, with the same arguments as before.
"""

from pathlib import Path

from verifix.agent.bugfix import BugFixAgent, make_workspace, workspace_diff
from verifix.harness.core import run
from verifix.harness.types import MAX_STEPS, RunResult
from verifix.models.base import ModelClient

__all__ = ["MAX_STEPS", "BugFixAgent", "RunResult", "make_workspace", "run_agent", "workspace_diff"]


def run_agent(task_dir: Path, model: ModelClient, max_steps: int = MAX_STEPS,
              verbose: bool = True, keep_workspace: bool = False, sandbox=None,
              tracer=None, grade=None, guard=None, prompt_style: str = "neutral",
              changes=()) -> RunResult:
    """See BugFixAgent for sandbox, grade, guard, prompt_style and changes, and run() for the rest."""
    agent = BugFixAgent(sandbox, grade, guard, prompt_style, changes)
    return run(agent, task_dir, model, max_steps=max_steps, verbose=verbose,
               keep_workspace=keep_workspace, tracer=tracer)
