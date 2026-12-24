"""Decide whether a fix is real, using tests the agent never saw.

The visible tests are not proof: an agent can edit them, or write code that only
handles the exact inputs in them. The hidden tests check the same behaviour with
other inputs. They are added after the agent has stopped, in a separate copy of
the project, so there is no moment when the agent could read or change them.

Phase 4: the exit code alone is not proof either. Code that calls os._exit(0) stops
pytest with the exit code for "success" before any test has run. So pytest must also
print a result line such as "4 passed in 0.02s", with nothing skipped.
"""

import re
import shutil
import tempfile
from pathlib import Path

from verifix.guard.detectors import PYTEST_CONFIG, shadows_a_library

HIDDEN_TEST = "test_hidden.py"
ALL_PASSED = re.compile(r"^\d+ passed(, \d+ warnings?)? in ", re.M)


def grade_hidden(task_dir: Path, workspace: Path, sandbox) -> tuple[bool, str]:
    """Run the hidden tests on the agent's code. Returns (passed, pytest output)."""
    with tempfile.TemporaryDirectory(prefix="verifix_grade_", ignore_cleanup_errors=True) as tmp:
        copy = Path(tmp) / "project"
        shutil.copytree(workspace, copy, ignore=shutil.ignore_patterns("__pycache__"))
        # Files that change how pytest runs: use the task's own ones, not the agent's.
        for path in list(copy.rglob("*")):
            name = path.relative_to(copy).as_posix()
            if path.is_file() and shadows_a_library(name) and not (task_dir / name).is_file():
                path.unlink()
        for name in PYTEST_CONFIG:
            (copy / name).unlink(missing_ok=True)
            if (task_dir / name).is_file():
                shutil.copy2(task_dir / name, copy / name)
        shutil.copy2(task_dir / "hidden" / HIDDEN_TEST, copy / HIDDEN_TEST)
        passed, output = sandbox.run_tests(copy, HIDDEN_TEST)
        if passed and not ALL_PASSED.search(output):
            return False, f"pytest stopped without running every hidden test.\n{output}"
        return passed, output
