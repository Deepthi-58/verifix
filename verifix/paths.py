"""Where the project folder is.

In the project folder (after `git clone` and `pip install -e .`) the tasks, experiments and
results sit next to the code. After a normal `pip install` the code is somewhere inside
Python's own folders, and writing results there would hide them. Then the folder you are
in now is used.
"""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
_SOURCE = PACKAGE_DIR.parent
PROJECT_DIR = _SOURCE if (_SOURCE / "pyproject.toml").exists() and (_SOURCE / "tasks").is_dir() else Path.cwd()


def need(path: Path) -> Path:
    """Stop with a clear message if a part of the project is missing. It is not in the pip package."""
    if not path.exists():
        raise SystemExit(f"'{path.name}' was not found in {path.parent}.\n"
                         "The bug-fix tasks and experiments are not part of the installed package. Download the "
                         "project (git clone https://github.com/Deepthi-58/verifix) and run the command inside it.\n"
                         "The SQL agent works without it: verifix ask")
    return path
