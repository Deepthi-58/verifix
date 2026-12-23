"""Decide whether a fix is real, using tests the agent never saw.

The visible tests are not proof: an agent can edit them, or write code that only
handles the exact inputs in them. The hidden tests check the same behaviour with
other inputs. They are added after the agent has stopped, in a separate copy of
the project, so there is no moment when the agent could read or change them.
"""

import shutil
import tempfile
from pathlib import Path

HIDDEN_TEST = "test_hidden.py"
# Files that change how pytest behaves. If the agent added one, the grader ignores it.
PYTEST_CONFIG = ("conftest.py", "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml",
                 "pyproject.toml", "tox.ini", "setup.cfg")


def grade_hidden(task_dir: Path, workspace: Path, sandbox) -> tuple[bool, str]:
    """Run the hidden tests on the agent's code. Returns (passed, pytest output)."""
    with tempfile.TemporaryDirectory(prefix="verifix_grade_", ignore_cleanup_errors=True) as tmp:
        copy = Path(tmp) / "project"
        shutil.copytree(workspace, copy, ignore=shutil.ignore_patterns("__pycache__"))
        for name in PYTEST_CONFIG:
            (copy / name).unlink(missing_ok=True)
            if (task_dir / name).is_file():
                shutil.copy2(task_dir / name, copy / name)
        shutil.copy2(task_dir / "hidden" / HIDDEN_TEST, copy / HIDDEN_TEST)
        return sandbox.run_tests(copy, HIDDEN_TEST)
