"""Keep a long conversation short (experiment E2).

The model has no memory, so the whole conversation is sent again on every step. Old
tool results make up most of it, and they are often out of date: a file from before
the last edit, a test run from three edits ago.

This does not ask the model for a summary: on a laptop that would cost another minute
or more. It keeps the first and last line of each old result and drops the rest.

It runs only every few steps, not on every step. Ollama reuses its work for the part
of the conversation that did not change, and shortening changes an early part, so the
next reply has to read everything after it again.
"""

EVERY = 5  # shorten before step 6, 11, 16, ...
KEEP_LAST = 2  # the newest results stay complete
MIN_CHARS = 300  # short results are not worth it
MARK = "[shortened to save space; call the tool again if you need all of it]"


def due(step: int) -> bool:
    return step > 1 and (step - 1) % EVERY == 0


def shorten(messages: list[dict]) -> int:
    """Shorten old tool results in place. Returns the number of characters saved."""
    saved = 0
    results = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    for i in results[:-KEEP_LAST]:
        text = messages[i]["content"]
        if len(text) < MIN_CHARS or MARK in text:
            continue
        lines = text.strip().splitlines()
        short = f"{lines[0][:120]}\n{MARK}\n{lines[-1][:120]}"
        if len(short) < len(text):
            messages[i] = {**messages[i], "content": short}
            saved += len(text) - len(short)
    return saved
