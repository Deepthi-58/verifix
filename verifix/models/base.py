"""Shared types for model clients.

Every client turns a provider's reply into the same ModelResponse, so the
agent loop never needs to know which provider it is talking to.

Messages use the OpenAI chat format internally:
    {"role": "system" | "user" | "assistant" | "tool", "content": ...}
An assistant message that calls tools also carries "tool_calls", and each
tool result message carries the "tool_call_id" it answers.
"""

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class ToolCall:
    id: str  # provider-assigned id; the tool result must echo it back
    name: str  # which tool the model wants, e.g. "read_file"
    arguments: dict[str, Any]  # already parsed from the model's JSON


@dataclass
class ModelResponse:
    text: str  # any plain text the model wrote (may be empty)
    tool_calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    raw_message: dict[str, Any] | None = None  # assistant message to append to history


class ModelClient(Protocol):
    name: str

    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse: ...
