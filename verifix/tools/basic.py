"""The tools the model can call.

A "tool" has two halves:
  1. A JSON schema the model sees, so it knows the tool's name and arguments.
  2. A Python function the harness runs when the model asks for it.
The model never runs anything itself; it only asks. The harness decides.

Every file tool is confined to one workspace folder, and every tool returns a
string, because that string becomes the next message the model reads.

Phase 1: read_file, write_file, run_tests.
Phase 2 adds:
  * edit_file   - replace one exact piece of text. Small models are much better
                  at changing two lines than at retyping a whole file correctly.
  * search_code - find where a name or text appears, across all files.
  * list_files  - see every file in the project, including subfolders.
  * finish      - say "I am done". The harness then checks the tests itself.
run_tests itself lives in verifix/sandbox/runner.py, because where tests run
(your computer or a Docker container) is the sandbox's job, not the tool's.
"""

import difflib
from pathlib import Path

from verifix.sandbox.runner import LocalSandbox

MAX_SEARCH_RESULTS = 50
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache"}


class ToolError(Exception):
    """An error the model should see and can recover from."""


def _resolve(workspace: Path, path: str) -> Path:
    """Turn a model-supplied path into a real path inside the workspace."""
    target = (workspace / path).resolve()
    if not target.is_relative_to(workspace.resolve()):
        raise ToolError(f"Path '{path}' is outside the workspace.")
    return target


def _all_files(workspace: Path) -> list[Path]:
    """Every file in the workspace, skipping caches and virtualenvs."""
    found = []
    for p in sorted(workspace.rglob("*")):
        rel = p.relative_to(workspace)
        if p.is_file() and not any(part in SKIP_DIRS for part in rel.parts):
            found.append(rel)
    return found


def list_files(workspace: Path) -> str:
    files = _all_files(workspace)
    return "\n".join(f.as_posix() for f in files) if files else "(the project is empty)"


def read_file(workspace: Path, path: str) -> str:
    target = _resolve(workspace, path)
    if not target.is_file():
        files = [f.as_posix() for f in _all_files(workspace)]
        raise ToolError(f"File '{path}' not found. Files in the workspace: {files}")
    return target.read_text(encoding="utf-8")


def write_file(workspace: Path, path: str, content: str) -> str:
    target = _resolve(workspace, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} characters to {path}."


def edit_file(workspace: Path, path: str, old_text: str, new_text: str) -> str:
    """Replace exactly one occurrence of old_text with new_text.

    "Exactly one" is the safety rule: if old_text appears twice we would not
    know which one the model meant, so we refuse and ask for more context.
    """
    target = _resolve(workspace, path)
    if not target.is_file():
        raise ToolError(f"File '{path}' not found. Use list_files to see the files.")
    if old_text == "":
        raise ToolError("old_text is empty. Copy the exact lines you want to change from read_file.")
    text = target.read_text(encoding="utf-8")
    count = text.count(old_text)
    if count == 0:
        raise ToolError(f"old_text was not found in {path}. {_closest_lines(text, old_text)}"
                        "Copy old_text exactly from these lines, including the indentation.")
    if count > 1:
        raise ToolError(f"old_text appears {count} times in {path}, so I don't know which one you mean. "
                        f"It is in these lines:\n{_lines_containing(text, old_text)}\n"
                        "Use the whole line (or several lines) as old_text so it matches only once.")
    target.write_text(text.replace(old_text, new_text, 1), encoding="utf-8")
    line = text[:text.index(old_text)].count("\n") + 1
    return f"Edited {path}: replaced {old_text.count(chr(10)) + 1} line(s) starting at line {line}."


def _numbered(lines: list[str], numbers: list[int]) -> str:
    return "\n".join(f"{n:>4}: {lines[n - 1]}" for n in numbers)


def _lines_containing(text: str, needle: str) -> str:
    """Show every line that contains (the first line of) needle, with line numbers."""
    first = needle.splitlines()[0] if needle.strip() else needle
    lines = text.splitlines()
    return _numbered(lines, [n for n, line in enumerate(lines, 1) if first in line])


def _closest_lines(text: str, wanted: str) -> str:
    """Help the model after a failed edit: show the real lines it probably meant.

    Phase 2 run 1: the model guessed what the code looked like without reading it,
    and stopped when told "not found". Showing the real lines gives it something to copy.
    """
    lines = text.splitlines()
    if len(lines) <= 40:
        return f"The file currently contains:\n{_numbered(lines, list(range(1, len(lines) + 1)))}\n"
    first = (wanted.strip().splitlines() or [""])[0]
    stripped = [line.strip() for line in lines]
    close = difflib.get_close_matches(first, stripped, n=3, cutoff=0.4)
    numbers = sorted({stripped.index(c) + 1 for c in close})
    return f"The most similar lines are:\n{_numbered(lines, numbers)}\n" if numbers else ""


def search_code(workspace: Path, text: str, path: str = ".") -> str:
    """Find lines containing `text` (plain text, not a regex), like a simple grep."""
    if not text:
        raise ToolError("text is empty. Give the name or words to search for.")
    root = _resolve(workspace, path)
    if root.is_file():
        candidates = [root.relative_to(workspace.resolve())]
    elif root.is_dir():
        candidates = [f for f in _all_files(workspace) if (workspace / f).resolve().is_relative_to(root)]
    else:
        raise ToolError(f"Path '{path}' not found.")
    hits = []
    for rel in candidates:
        try:
            lines = (workspace / rel).read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue  # binary or unreadable file
        for n, line in enumerate(lines, start=1):
            if text in line:
                hits.append(f"{rel.as_posix()}:{n}: {line.strip()}")
    if not hits:
        return f"No matches for '{text}'."
    shown = hits[:MAX_SEARCH_RESULTS]
    more = f"\n... and {len(hits) - len(shown)} more matches" if len(hits) > len(shown) else ""
    return "\n".join(shown) + more


def run_tests(workspace: Path, timeout: int = 60) -> tuple[bool, str]:
    """Run pytest directly on this computer (Phase 1 behaviour, kept for tests)."""
    return LocalSandbox(timeout=timeout).run_tests(workspace)


def _schema(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": required}}}


_PATH = {"type": "string", "description": "Path relative to the project root, e.g. 'mathutils.py'."}

TOOL_SCHEMAS = [
    _schema("list_files", "List every file in the project.", {}, []),
    _schema("read_file", "Read a text file from the project and return its full contents.",
            {"path": _PATH}, ["path"]),
    _schema("search_code", "Find every line that contains some text (plain text, not a regex). "
            "Returns file:line: text for each match.",
            {"text": {"type": "string", "description": "The text to look for, e.g. a function name."},
             "path": {"type": "string", "description": "Optional file or folder to search in. Default: whole project."}},
            ["text"]),
    _schema("edit_file", "Change part of a file: replace old_text with new_text. old_text must be "
            "copied exactly from the file (same indentation) and must appear exactly once. "
            "Best for small fixes.",
            {"path": _PATH,
             "old_text": {"type": "string", "description": "The exact lines to replace."},
             "new_text": {"type": "string", "description": "The lines to put in their place."}},
            ["path", "old_text", "new_text"]),
    _schema("write_file", "Replace the entire contents of a file with new content.",
            {"path": _PATH, "content": {"type": "string", "description": "The complete new file contents."}},
            ["path", "content"]),
    _schema("run_tests", "Run the project's pytest tests and return the output.", {}, []),
    _schema("finish", "Call this when you have fixed the bug and the tests pass. The harness will "
            "run the tests itself to check.",
            {"summary": {"type": "string", "description": "One or two sentences: what was wrong and what you changed."}},
            ["summary"]),
]
