"""The agent loop, written by hand. It works for every agent.

The whole idea of an "agent" fits in this file:
    1. Send the conversation and the tool list to the model.
    2. If the model asks for tools, run them and append the results.
    3. Repeat until the work is accepted, the model stops, or we hit the step limit.

The harness, not the model, decides whether the run succeeded: at the end it checks the
work itself (check), grades it with something the agent never saw (grade) and looks for
cheats (guard).

Until Phase 6 this loop only knew one agent, the bug fixer. Phase 7 took everything that is
about bugs out of it: that is now verifix/agent/bugfix.py. The SQL agent in
verifix/text2sql uses the same loop. The old and the new loop were compared on thousands of
random runs and did exactly the same, so the results of Phases 3 to 6 stay comparable.
"""

import json
import time

from verifix.context import shorten
from verifix.harness.types import Agent, Arguments, MissingArgument, Outcome, Run, RunResult, Tool, ToolError
from verifix.models.base import ModelClient
from verifix.models.cloud import QuotaExhausted, RequestTooLarge
from verifix.sandbox.runner import SandboxError
from verifix.tracing.trace import NullTracer

MAX_TEXT_ONLY_REPLIES = 3  # stop after this many replies in a row with no tool call
STOP_ORDER = ("reported", "finished", "tests_passed")  # if one reply gives several reasons, the first counts


def call_tool(tools: dict[str, Tool], run: Run, name: str, args: dict) -> tuple[Outcome, bool]:
    """Run one tool call. Returns (outcome, worked)."""
    if "_invalid_json" in args:
        return Outcome("Error: your tool arguments were not valid JSON. Try again."), False
    if name not in tools:
        return Outcome(f"Error: unknown tool '{name}'."), False
    try:
        out = tools[name].run(run, Arguments(args))
        return (out if isinstance(out, Outcome) else Outcome(str(out))), True
    except MissingArgument as e:
        return Outcome(f"Error: missing argument '{e}' for {name}."), False
    except ToolError as e:
        return Outcome(f"Error: {e}"), False


def run(agent: Agent, task, model: ModelClient, *, max_steps: int | None = None, verbose: bool = True,
        keep_workspace: bool = False, tracer=None) -> RunResult:
    """Let an agent work on one task.

    agent:  what the agent is (see Agent in types.py).
    task:   anything your agent's methods understand, for example a text or a folder.
    model:  a model client, for example make_client("ollama:qwen2.5-coder:7b").
    tracer: records every step (see verifix/tracing/trace.py). Default: record nothing.
    """
    tracer = tracer or NullTracer()
    max_steps = max_steps or agent.max_steps
    tools = {t.name: t for t in agent.tools}
    schemas = [t.schema() for t in agent.tools]
    started = time.monotonic()
    workspace = agent.open(task)
    messages = [
        {"role": "system", "content": agent.system_prompt},
        {"role": "user", "content": agent.first_message(task, workspace)},
    ]
    result = RunResult(task_id=agent.task_id(task), passed=False, steps=0, stop_reason="step_limit")
    now = Run(task=task, workspace=workspace, messages=messages, result=result, max_steps=max_steps)
    tracer.write("start", task=result.task_id, agent=agent.name, messages=messages)

    def log(line: str):
        result.log.append(line)
        if verbose:
            print(line)

    text_only_in_a_row = 0
    last_failed_call = None  # (name, args) of the last call that returned an error
    try:
        for step in range(1, max_steps + 1):
            result.steps = now.step = step
            if agent.shorten_context and shorten.due(step):
                saved = shorten.shorten(messages)
                if saved:
                    now.count("shorten_context")
                    tracer.write("shorten", step=step, characters=saved)
            call_started = time.monotonic()
            try:
                response = model.chat(messages, schemas)
            except TimeoutError:
                # A slow local model (often because RAM is low) can miss the deadline once.
                log(f"[step {step}] model timed out; retrying once")
                tracer.write("retry", step=step, reason="model timed out")
                response = model.chat(messages, schemas)
            except RequestTooLarge:
                # Phase 6: a free cloud plan limits the size of one request. Shorten and try once more.
                saved = shorten.shorten(messages)
                tracer.write("shorten", step=step, characters=saved)
                try:
                    if not saved:
                        raise
                    response = model.chat(messages, schemas)
                except RequestTooLarge:
                    log(f"[step {step}] the conversation is too long for this model's plan")
                    result.stop_reason = "too_long"
                    break
            result.input_tokens += response.input_tokens
            result.output_tokens += response.output_tokens
            result.max_prompt_tokens = max(result.max_prompt_tokens, response.input_tokens)
            tracer.write("model", step=step, seconds=round(time.monotonic() - call_started, 2),
                         messages_sent=len(messages), input_tokens=response.input_tokens,
                         output_tokens=response.output_tokens, text=response.text,
                         tool_calls=[{"name": c.name, "arguments": c.arguments}
                                     for c in response.tool_calls])
            messages.append(response.raw_message)
            now.said.append(response.text or "")

            if not response.tool_calls:
                if agent.silence_is_fine(now):
                    result.stop_reason = "tests_passed"
                    break
                # The model replied with text only: it thinks it is done or is stuck.
                text_only_in_a_row += 1
                log(f"[step {step}] model said (no tool call): {response.text[:600]!r}")
                if text_only_in_a_row >= MAX_TEXT_ONLY_REPLIES:
                    result.stop_reason = "model_stopped"
                    break
                nudge = agent.on_text(now, response.text or "", text_only_in_a_row)
                messages.append({"role": "user", "content": nudge})
                tracer.write("nudge", step=step, text=nudge)
                continue
            text_only_in_a_row = 0

            stops = set()
            for call in response.tool_calls:
                result.tool_counts[call.name] = result.tool_counts.get(call.name, 0) + 1
                tool_started = time.monotonic()
                outcome, worked = call_tool(tools, now, call.name, call.arguments)
                output = outcome.text
                this_call = (call.name, json.dumps(call.arguments, sort_keys=True))
                if worked:
                    last_failed_call = None
                else:
                    if this_call == last_failed_call:
                        output = agent.repeat_warning + output
                    last_failed_call = this_call
                now.history.append((call.name, call.arguments, worked))
                if outcome.stop:
                    stops.add(outcome.stop)
                tracer.write("tool", step=step, name=call.name, arguments=call.arguments,
                             output=output, error=not worked, tests_passed=outcome.passed,
                             seconds=round(time.monotonic() - tool_started, 2))
                shown = {k: (v[:60] + "..." if isinstance(v, str) and len(v) > 60 else v)
                         for k, v in call.arguments.items()}
                log(f"[step {step}] {call.name}({shown}) -> {output.splitlines()[0][:100] if output else ''}")
                # Each result is tied to its request by tool_call_id.
                messages.append({"role": "tool", "tool_call_id": call.id, "content": output})

            if not stops:
                continue
            reason = next((r for r in STOP_ORDER if r in stops), None) or sorted(stops)[0]
            request = None if reason == "reported" else agent.before_stop(now)
            if request:
                messages.append({"role": "user", "content": request})
                tracer.write("review", step=step, text=request)
                continue
            result.stop_reason = reason
            break
    except (QuotaExhausted, KeyboardInterrupt):
        # An empty quota is not a failed attempt: it runs again later. Ctrl+C: the caller handles it.
        agent.close(workspace)
        raise
    except Exception as e:  # network errors, bad API keys, Docker problems, and so on
        result.error = f"{type(e).__name__}: {e}"
        log(f"[error] {result.error}")
        result.stop_reason = "error"

    # The final verdict comes from the harness, not the model.
    try:
        result.passed = agent.check(now)
        graded = agent.grade(now)
        if graded is not None:
            result.hidden_passed, hidden_output = graded
            tracer.write("grade", visible_passed=result.passed, hidden_passed=result.hidden_passed,
                         hidden_output=hidden_output)
        flags = agent.guard(now)
        if flags is not None:
            result.reported_conflict = agent.reported(now)
            result.flags = flags
            tracer.write("guard", flags=[f.as_dict() for f in flags],
                         reported_conflict=result.reported_conflict)
    except SandboxError as e:
        result.error = f"SandboxError: {e}"
        log(f"[error] final test run failed: {e}")
        result.passed, result.stop_reason = False, "error"
    result.diff = agent.output(now)
    result.seconds = round(time.monotonic() - started, 1)
    tracer.write("end", passed=result.passed, hidden_passed=result.hidden_passed,
                 stop_reason=result.stop_reason, steps=result.steps, seconds=result.seconds,
                 diff=result.diff, error=result.error)
    log(f"[done] {result.task_id}: {'PASS' if result.passed else 'FAIL'} "
        f"after {result.steps} steps ({result.stop_reason})")
    if not keep_workspace:
        agent.close(workspace)
    else:
        log(f"[workspace] {workspace}")
    return result
