"""A scripted model for testing the loop without any API calls.

You give it a list of replies in advance; each chat() call returns the next
one. Unit tests use it to check the loop's logic deterministically.
"""

import json

from .base import ModelResponse, ToolCall


class ScriptedModel:
    name = "scripted"

    def __init__(self, script: list[list[tuple[str, dict]] | str]):
        # Each item is either a list of (tool_name, args) calls, or plain text.
        self.script = list(script)
        self.calls_seen: list[list[dict]] = []

    def chat(self, messages, tools):
        self.calls_seen.append(list(messages))
        step = self.script.pop(0) if self.script else "I have nothing more to do."
        if isinstance(step, str):
            return ModelResponse(text=step, raw_message={"role": "assistant", "content": step})
        calls = [ToolCall(id=f"call_{len(self.calls_seen)}_{i}", name=n, arguments=a)
                 for i, (n, a) in enumerate(step)]
        raw = {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {"id": c.id, "type": "function",
                 "function": {"name": c.name, "arguments": json.dumps(c.arguments)}}
                for c in calls
            ],
        }
        return ModelResponse(text="", tool_calls=calls, raw_message=raw)
