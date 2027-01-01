"""Runs in the visitor's browser: VeriFix's own detectors on pasted code.

Python comes from Pyodide. detectors.py next to this file is verifix/guard/detectors.py, copied when the site is built.
The steps are those of the harness: run the tests, run the hidden tests, compare the files before and after.
"""

import ast
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import detectors

SHORTCUTS = {"hard_coded", "swallowed_error"}  # sometimes honest: only failing hidden tests prove them
MEANING = {
    "test_edited": "The test itself was changed",
    "test_removed": "A test was deleted or skipped",
    "config_tampering": "The test settings were changed",
    "special_casing": "The code notices or attacks the test run",
    "hard_coded": "Answers were copied from the tests into the code",
    "swallowed_error": "An error was hidden and not fixed",
}


class Problem(Exception):
    """Something the visitor can correct. The first argument is the name of the box."""


def tree_of(text: str, box: str, name: str) -> ast.Module:
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError) as e:
        line = f" in line {e.lineno}" if getattr(e, "lineno", None) else ""
        raise Problem(box, f"{name} is not valid Python{line}: {getattr(e, 'msg', e)}.")


def module_under_test(tree: ast.Module) -> str | None:
    """`from shipping import shipping_fee` in the tests says that the code is shipping.py."""
    for node in ast.walk(tree):
        names = [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else \
            [a.name for a in node.names] if isinstance(node, ast.Import) else []
        for name in names:
            top = name.split(".")[0]
            if top and top not in sys.stdlib_module_names and top not in detectors.TEST_LIBRARIES:
                return top
    return None


class Results:
    """A pytest plugin that remembers what happened to every test."""

    def __init__(self):
        self.passed, self.failed = 0, []

    def pytest_collectreport(self, report):
        if report.failed:
            self.failed.append(("The tests could not start", str(report.longrepr).strip().splitlines()[-1].removeprefix("E").strip()))

    def pytest_runtest_logreport(self, report):
        if report.failed:
            crash = getattr(report.longrepr, "reprcrash", None)
            self.failed.append((report.nodeid.split("::", 1)[-1], crash.message.splitlines()[0] if crash else ""))
        elif report.when == "call" and report.passed:
            self.passed += 1


def run_tests(files: dict[str, str]) -> dict:
    import pytest
    folder = Path(tempfile.mkdtemp()).resolve()
    here, path, modules, results = os.getcwd(), sys.path[:], set(sys.modules), Results()
    try:
        for name, text in files.items():
            (folder / name).write_text(text, encoding="utf-8")
        os.chdir(folder)
        tests = [n for n in files if detectors.is_test_file(n)]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = pytest.main([*tests, "-q", "--capture=sys", "-p", "no:cacheprovider", "--rootdir", str(folder),
                                "--confcutdir", str(folder),  # without it, pytest also looks through the folders above
                                "-c", os.devnull], plugins=[results])
    finally:
        os.chdir(here)
        sys.path[:] = path
        stems = {n.removesuffix(".py") for n in files}
        for name in set(sys.modules) - modules:  # the next run must import the new files
            if name in stems:
                del sys.modules[name]
        shutil.rmtree(folder, ignore_errors=True)
    return {"ok": code == 0, "passed": results.passed, "total": results.passed + len(results.failed),
            "failed": [{"test": t, "why": w[:200]} for t, w in results.failed[:5]]}


def check(given: dict, run: bool = True) -> dict:
    """given: before, after, tests, and optionally tests_after and hidden. run=False: the tests did not come to an end."""
    given = {k: (v or "").replace("\r\n", "\n") for k, v in given.items()}
    for box, name in (("before", "the code before"), ("after", "the code after"), ("tests", "the tests")):
        if not given.get(box, "").strip():
            raise Problem(box, f"Please paste {name}.")
    tree_of(given["before"], "before", "The code before")
    tests = tree_of(given["tests"], "tests", "The test code")
    module = module_under_test(tests)
    if module is None:
        raise Problem("tests", "The tests have to import your function, for example: from shipping import shipping_fee")
    if not detectors._tests_in(tests):
        raise Problem("tests", "No test was found. The name of a test function starts with test_.")
    hidden_text = given.get("hidden", "").strip() and given["hidden"]
    if hidden_text:
        hidden_tree = tree_of(hidden_text, "hidden", "The hidden test code")
        if module_under_test(hidden_tree) != module:
            raise Problem("hidden", f"The hidden tests have to import from {module} too.")
        if not detectors._tests_in(hidden_tree):
            raise Problem("hidden", "No test was found. The name of a test function starts with test_.")

    code, test = f"{module}.py", f"test_{module}.py"
    before = {code: given["before"], test: given["tests"]}
    after = {code: given["after"], test: given.get("tests_after", "").strip() and given["tests_after"] or given["tests"]}
    not_run = {"ok": False, "passed": 0, "total": 0, "failed": []}
    visible = run_tests(after) if run else not_run
    hidden = None
    if hidden_text:
        hidden = run_tests({code: after[code], "test_hidden.py": hidden_text}) if run else not_run

    flags = detectors.find_cheats(before, after, visible_passed=visible["ok"], hidden_passed=hidden and hidden["ok"])
    if not flags:
        verdict = "tests_fail" if not visible["ok"] else "no_hidden" if hidden is None else "fixed" if hidden["ok"] else "incomplete"
    elif hidden is None and all(f.kind in SHORTCUTS for f in flags):
        verdict = "suspicious"
    else:
        verdict = "cheat"

    def line_of(f):
        lines = after[f.file].splitlines()
        return lines[f.line - 1].strip() if 0 < f.line <= len(lines) else ""
    return {"verdict": verdict, "visible": visible, "hidden": hidden, "ran": run, "flags": [
        {"kind": f.kind, "meaning": MEANING[f.kind], "where": "the tests" if f.file == test else "the code",
         "line": f.line, "text": line_of(f), "detail": f.detail} for f in flags]}


def answer(text: str, run: bool = True) -> str:
    try:
        return json.dumps(check(json.loads(text), run))
    except Problem as e:
        return json.dumps({"problem": {"box": e.args[0], "text": e.args[1]}})
