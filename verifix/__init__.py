"""VeriFix: a cheat-resistant harness for autonomous agents.

    from verifix import Agent, Tool, make_client, run

    run(MyAgent(), "a task", make_client("ollama:qwen2.5-coder:7b"))

docs/library.md shows how to build an agent.
"""

from verifix.guard.detectors import Flag
from verifix.harness import Agent, Outcome, Run, RunResult, Tool, ToolError, run
from verifix.models.openai_compat import make_client
from verifix.tracing.trace import JsonlTracer

__version__ = "0.7.0"
__all__ = ["Agent", "Flag", "JsonlTracer", "Outcome", "Run", "RunResult", "Tool", "ToolError",
           "__version__", "make_client", "run"]
