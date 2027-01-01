"""What a free cloud model needs on top of openai_compat.py: patience.

A free plan has limits per minute and per day. When a limit is reached the server answers
"429 Too Many Requests" and says how long to wait. This client waits and tries again, and it
counts the waiting time, so that waiting is not mistaken for a slow model.

    limit per minute, or a short wait   wait, then send the same request again
    limit per day with a long wait      QuotaExhausted: stop, and continue another day
    request larger than the limit       RequestTooLarge: the loop shortens the conversation
    connection lost, server error       try again a few times
    the model wrote a broken tool call  treated like any other reply that is not a tool call
"""

import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from verifix.paths import PROJECT_DIR

from .base import ModelResponse
from .openai_compat import OpenAICompatClient, parse_text_tool_calls

GROQ_URL = "https://api.groq.com/openai/v1"
ENV_FILE = PROJECT_DIR / ".env"
MAX_WAIT = 45 * 60  # seconds. A longer wait means: come back later
RETRY_PAUSES = (5, 15, 45, 90, 180)  # seconds, after a lost connection or a server error
NO_KEY = ("There is no Groq key yet. Make a free one at https://console.groq.com/keys, then put it in a file "
          "called .env in the project folder, as one line:  GROQ_API_KEY=gsk_...")


class QuotaExhausted(Exception):
    """The free plan is used up for now. `wait` is the number of seconds until it is worth trying again."""

    def __init__(self, model: str, wait: float):
        super().__init__(f"the free limit of {model} is used up")
        self.model, self.wait = model, wait


class RequestTooLarge(Exception):
    """The conversation is longer than the free plan accepts in one request."""


def read_key(name: str, env_file: Path | None = None) -> str | None:
    """An API key from the environment, or from the .env file. That file is never sent to GitHub."""
    if os.environ.get(name):
        return os.environ[name].strip()
    path = env_file or ENV_FILE
    if not path.exists():
        return None
    data = path.read_bytes()
    # PowerShell's ">" writes UTF-16. Notepad may add a byte order mark.
    text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")
    for line in text.splitlines():
        key, _, value = line.partition("=")
        if key.strip() == name and value.strip():
            return value.strip().strip("\"'")
    return None


def wait_time(headers, message: str) -> float:
    """How long the server asks us to wait, in seconds."""
    try:
        return float(headers.get("retry-after"))
    except (TypeError, ValueError):
        pass
    m = re.search(r"try again in (?:(\d+)h)?(?:(\d+)m(?!s))?(?:([\d.]+)(ms|s))?", message)
    if not m or not any(m.groups()):
        return 60.0
    hours, minutes, amount, unit = m.groups()
    return int(hours or 0) * 3600 + int(minutes or 0) * 60 + float(amount or 0) / (1000 if unit == "ms" else 1)


class CloudClient(OpenAICompatClient):
    """The same chat() as the parent class, with waiting and retrying around it."""

    waited = 0.0  # seconds spent waiting for the free plan or the network, not for the model

    def _pause(self, seconds: float, why: str) -> None:
        if seconds >= 60:
            print(f"      {self.model}: {why}. Waiting {seconds / 60:.0f} min (this is normal)...", flush=True)
        self.waited += seconds
        time.sleep(seconds)

    def _send(self, req: urllib.request.Request) -> dict:
        # Without a name of its own, Python's default one is refused by Groq (error 1010).
        req.add_header("User-Agent", "verifix/0.7")
        pauses = iter(RETRY_PAUSES)
        while True:
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return json.loads(resp.read())
            except urllib.error.HTTPError as e:
                body = e.read().decode(errors="replace")
                if e.code == 429:
                    wait = wait_time(e.headers, body)
                    if wait > MAX_WAIT:
                        raise QuotaExhausted(self.model, wait) from e
                    self._pause(wait + 1, "free limit reached")
                    continue
                if e.code == 413:
                    raise RequestTooLarge(body[:300]) from e
                pause = next(pauses, None) if e.code >= 498 else None
                if pause is None:
                    raise ApiError(e.code, body) from e
                self._pause(pause, f"server error {e.code}")
            except TimeoutError:
                raise  # the loop handles a slow model
            except (urllib.error.URLError, ConnectionError, http.client.HTTPException) as e:
                pause = next(pauses, None)
                if pause is None:
                    raise
                self._pause(pause, f"no connection ({e})")

    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse:
        try:
            return super().chat(messages, tools)
        except ApiError as e:
            failed = e.failed_generation()
            if failed is None:
                raise
            # Groq checks tool calls itself, and refuses a reply with a broken one. Ollama would
            # hand us that reply. Do the same here, so both kinds of model get a second chance.
            calls = parse_text_tool_calls(failed, {t["function"]["name"] for t in tools})
            raw = {"role": "assistant", "content": failed}
            if calls:
                raw = {"role": "assistant", "content": "", "tool_calls": [
                    {"id": c.id, "type": "function",
                     "function": {"name": c.name, "arguments": json.dumps(c.arguments)}} for c in calls]}
            # The refusal does not say how many tokens were used. About 4 characters are one token.
            return ModelResponse(text=raw["content"], tool_calls=calls, raw_message=raw,
                                 input_tokens=len(json.dumps([messages, tools])) // 4,
                                 output_tokens=len(failed) // 4)


class ApiError(RuntimeError):
    def __init__(self, code: int, body: str):
        super().__init__(f"Model API error {code}: {body[:500]}")
        self.code, self.body = code, body

    def failed_generation(self) -> str | None:
        """What the model wrote, if the server refused it because of a broken tool call."""
        try:
            error = json.loads(self.body)["error"]
        except (ValueError, KeyError, TypeError):
            return None
        if self.code != 400 or not isinstance(error, dict):
            return None
        failed = error.get("failed_generation")
        if failed is None:
            return "" if error.get("code") == "tool_use_failed" else None
        return failed if isinstance(failed, str) else json.dumps(failed)


def groq_client(model: str, temperature: float, seed: int | None) -> CloudClient:
    key = read_key("GROQ_API_KEY")
    if not key:
        raise SystemExit(NO_KEY)
    return CloudClient(model=model, base_url=os.environ.get("GROQ_BASE_URL", GROQ_URL), api_key=key,
                       temperature=temperature, timeout=120.0, seed=seed)


def check_groq(model: str) -> None:
    """Is the key valid, and does the model still exist? This uses none of the daily requests for the model."""
    client = groq_client(model, 0.0, None)
    req = urllib.request.Request(f"{client.base_url}/models", headers={"Authorization": f"Bearer {client.api_key}"})
    try:
        names = sorted(m["id"] for m in client._send(req).get("data") or [])
    except ApiError as e:
        if e.code == 401:
            raise SystemExit("Groq does not accept this key. Copy it again from https://console.groq.com/keys "
                             "into the .env file: one line, GROQ_API_KEY=gsk_...")
        raise SystemExit(f"Groq answered with an error. {e}")
    except (OSError, http.client.HTTPException) as e:
        raise SystemExit(f"Groq cannot be reached. Check the internet connection. ({e})")
    if model not in names:
        raise SystemExit(f"Groq no longer has the model '{model}'. Choose another one in models.toml.\n"
                         f"Groq has: {', '.join(names)}")
