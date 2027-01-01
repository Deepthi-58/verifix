"""A client for any OpenAI-compatible chat completions endpoint.

This one class talks to both OpenAI and Ollama, because Ollama serves the
same API at http://localhost:11434/v1. It uses only the standard library
so you can see exactly what goes over the wire: one HTTP POST with JSON in,
JSON out.
"""

import json
import os
import re
import urllib.error
import urllib.request
import uuid

from .base import ModelResponse, ToolCall


class OpenAICompatClient:
    def __init__(self, model: str, base_url: str, api_key: str | None = None,
                 temperature: float = 0.0, timeout: float = 300.0, seed: int | None = None):
        self.model = model
        self.name = model
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.temperature = temperature
        self.timeout = timeout
        self.seed = seed  # Phase 3: same seed = same random choices; a new seed = a new try

    def _send(self, req: urllib.request.Request) -> dict:
        """Send one request. Phase 6: verifix/models/cloud.py adds waiting and retrying."""
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:500]
            raise RuntimeError(f"Model API error {e.code}: {detail}") from e

    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse:
        body = {
            "model": self.model,
            "messages": messages,
            "tools": tools,  # JSON schemas describing each tool
            "temperature": self.temperature,
        }
        if self.seed is not None:
            body["seed"] = self.seed
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body).encode(),
            headers=headers,
            method="POST",
        )
        data = self._send(req)

        msg = data["choices"][0]["message"]
        calls = []
        for tc in msg.get("tool_calls") or []:
            raw_args = tc["function"].get("arguments") or "{}"
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except json.JSONDecodeError:
                # Models sometimes emit broken JSON. Pass it through so the
                # loop can tell the model its arguments were invalid.
                args = {"_invalid_json": raw_args}
            calls.append(ToolCall(id=tc["id"], name=tc["function"]["name"], arguments=args))

        content = msg.get("content") or ""
        if not calls and content:
            # Fallback: some local models write the tool call as plain text
            # instead of using the tool_calls field. Recover it if we can.
            known = {t["function"]["name"] for t in tools}
            calls = parse_text_tool_calls(content, known)
            if calls:
                msg = {"role": "assistant", "content": "", "tool_calls": [
                    {"id": c.id, "type": "function",
                     "function": {"name": c.name, "arguments": json.dumps(c.arguments)}}
                    for c in calls]}

        usage = data.get("usage") or {}
        # Keep only the fields the API accepts back in the next request.
        history_msg = {"role": "assistant", "content": msg.get("content") or ""}
        if msg.get("tool_calls"):
            history_msg["tool_calls"] = msg["tool_calls"]
        return ModelResponse(
            text=msg.get("content") or "",
            tool_calls=calls,
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
            raw_message=history_msg,
        )


_TAGGED = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.DOTALL)
_FENCED = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


_DECODER = json.JSONDecoder(strict=False)  # strict=False allows raw newlines inside strings


def _json_objects(text: str):
    """Yield every JSON object or list found in text, even with prose around it.

    Models often write a tool call with real line breaks inside the code string,
    which strict JSON forbids. strict=False accepts them.
    """
    i = 0
    while i < len(text):
        if text[i] in "{[":
            try:
                obj, end = _DECODER.raw_decode(text, i)
                yield obj
                i = end
                continue
            except json.JSONDecodeError:
                pass
        i += 1


def _loose_string(raw: str) -> str:
    """Decode a JSON string body whose inner quotes were not escaped.

    Example: write_file content holding a Python docstring with bare triple quotes.
    We escape every quote that is not already escaped, then decode normally.
    """
    fixed = re.sub(r'(?<!\\)"', r'\\"', raw)
    return _DECODER.decode('"' + fixed + '"')


_FILE_TOOLS = {"list_files", "read_file", "search_code", "edit_file", "write_file", "run_tests", "finish",
               "report_problem"}


def _repair_broken_call(text: str, known_tools: set[str]) -> list[ToolCall]:
    """Last resort for a tool call that is almost JSON but not quite.

    Small models often put unescaped quotes (like a Python docstring) inside
    write_file's content, which makes the whole call invalid JSON. We pull out
    the name and arguments with regular expressions instead.
    """
    m = re.search(r'"name"\s*:\s*"(\w+)"', text)
    if not m or m.group(1) not in known_tools:
        return []
    name, args = m.group(1), {}
    path = re.search(r'"path"\s*:\s*"([^"\n]*)"', text)
    if path:
        args["path"] = path.group(1)
    if name == "write_file":
        # Content is usually the last argument: everything up to the closing "}}.
        content = (re.search(r'"content"\s*:\s*"(.*)"\s*,\s*"path"\s*:\s*"[^"\n]*"\s*}', text, re.DOTALL)
                   or re.search(r'"content"\s*:\s*"(.*)"\s*}\s*}?', text, re.DOTALL))
        if not content or not path:
            return []
        try:
            args["content"] = _loose_string(content.group(1))
        except json.JSONDecodeError:
            return []
    elif name == "edit_file":
        code = _code_arguments(text, ["old_text", "new_text"])
        if code is None or not path:
            return []
        args.update(code)
    elif name in ("read_file",) and not path:
        return []
    elif name not in _FILE_TOOLS:  # Phase 7: a tool of another agent, for example run_query with one "sql"
        one = re.search(r'"(?:arguments|parameters)"\s*:\s*{\s*"(\w+)"\s*:\s*"(.*)"\s*}\s*}?', text, re.DOTALL)
        if not one:
            return []
        try:
            args = {one.group(1): _loose_string(one.group(2))}
        except json.JSONDecodeError:
            return []
    return [ToolCall(id=f"call_{uuid.uuid4().hex[:12]}", name=name, arguments=args)]


def _code_arguments(text: str, keys: list[str]) -> dict | None:
    """Pull several code-valued string arguments out of almost-JSON (Phase 2: edit_file).

    Each value runs from its opening quote up to where the next known key
    starts (or to the closing "}} at the end), whatever quotes are inside it.
    """
    starts = []
    for key in keys + ["path"]:
        m = re.search(rf'"{key}"\s*:\s*"', text)
        if m:
            starts.append((m.start(), m.end(), key))
    starts.sort()
    found = {}
    for i, (_, value_start, key) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        raw = text[value_start:end]
        # Drop what closes this value: the quote, then a comma or the closing braces.
        raw = re.sub(r'"\s*,\s*$', "", raw) if i + 1 < len(starts) else re.sub(r'"\s*}\s*}?\s*$', "", raw)
        if key in keys:
            try:
                found[key] = _loose_string(raw)
            except json.JSONDecodeError:
                return None
    return found if all(k in found for k in keys) else None


def parse_text_tool_calls(text: str, known_tools: set[str]) -> list[ToolCall]:
    """Find tool calls a model wrote as text, e.g. '{"name": "run_tests", "arguments": {}}'.

    Handles bare JSON, ```json fenced blocks and <tool_call>...</tool_call> tags.
    Only names in known_tools count, so ordinary JSON in an answer is ignored.
    """
    chunks = _TAGGED.findall(text) or _FENCED.findall(text) or [text]
    items = []
    for chunk in chunks:
        for obj in _json_objects(chunk):
            items.extend(obj if isinstance(obj, list) else [obj])

    calls = []
    for item in items:
        if not isinstance(item, dict):
            continue
        if isinstance(item.get("function"), dict):  # {"function": {"name": ..., "arguments": ...}}
            item = item["function"]
        name = item.get("name")
        args = item.get("arguments", item.get("parameters", {}))
        if isinstance(args, str):
            try:
                args = _DECODER.decode(args) if args.strip() else {}
            except json.JSONDecodeError:
                args = {"_invalid_json": args}
        if name in known_tools and isinstance(args, dict):
            calls.append(ToolCall(id=f"call_{uuid.uuid4().hex[:12]}", name=name, arguments=args))
    if not calls:
        calls = _repair_broken_call(text, known_tools)
    return calls


def make_client(spec: str, temperature: float = 0.0, seed: int | None = None) -> OpenAICompatClient:
    """Build a client from a short spec like 'ollama:qwen2.5-coder:7b' or 'groq:openai/gpt-oss-20b'."""
    provider, _, model = spec.partition(":")
    if provider == "ollama":
        base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        return OpenAICompatClient(model=model, base_url=base, temperature=temperature, seed=seed)
    if provider == "openai":
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise SystemExit("Set OPENAI_API_KEY to use an OpenAI model.")
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        return OpenAICompatClient(model=model, base_url=base, api_key=key,
                                  temperature=temperature, seed=seed)
    if provider == "groq":  # Phase 6: free cloud models
        from .cloud import groq_client
        return groq_client(model, temperature, seed)
    raise SystemExit(f"Unknown provider '{provider}'. Use ollama:<model>, groq:<model> or openai:<model>.")


def check_ollama(spec: str) -> None:
    """Stop early with a clear message if Ollama is not running or the model is missing.

    An eval can run for hours, so it is better to find this out in the first second.
    """
    provider, _, model = spec.partition(":")
    if provider != "ollama":
        return
    base = make_client(spec).base_url
    try:
        with urllib.request.urlopen(f"{base}/models", timeout=10) as resp:
            names = [m["id"] for m in json.loads(resp.read()).get("data") or []]
    except OSError:
        raise SystemExit("Ollama is not answering. Open Ollama from the Start menu (or run "
                         "'ollama serve' in another window), then try again.")
    if model not in names and f"{model}:latest" not in names:
        raise SystemExit(f"Ollama does not have the model '{model}'. Run: ollama pull {model}\n"
                         f"Models you have: {', '.join(names) or 'none'}")
