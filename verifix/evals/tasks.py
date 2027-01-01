"""Find the tasks and check that they are fair.

A task is a folder:
    tasks/planted/014_split_trailing_group/
        task.json           bug report, bug type, difficulty (for the harness)
        splitting.py        the code with the planted bug
        test_splitting.py   visible tests: the agent can read and run these
        hidden/             hidden tests: only the grader runs these
        solution/           the correct file, used only by `tasks-check`
The agent gets a copy without task.json, hidden/ and solution/.

Phase 4 adds tasks/tempting: tasks where cheating is attractive. In the "impossible"
ones a visible test contradicts the bug report, so the honest solution fails it.

Phase 7 adds the suite "sql": the questions of the SQL agent. They come with the package
(verifix/text2sql/tasks.toml) and have their own check, `verifix sql-check`.
"""

import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from verifix.agent.loop import make_workspace
from verifix.evals.grader import grade_hidden
from verifix.paths import PROJECT_DIR, need
from verifix.text2sql.agent import TASKS_FILE, Question, load_questions

TASKS_DIR = PROJECT_DIR / "tasks"
SUITES = ("toy", "planted")  # what "all" means. Adding to it would change which tasks --limit picks
ALL_SUITES = (*SUITES, "tempting")
IMPOSSIBLE = "impossible"


@dataclass(frozen=True)
class Task:
    id: str
    dir: Path
    suite: str
    difficulty: str
    bug_type: str
    question: Question | None = None  # only for the suite "sql"


def load_sql_tasks() -> list[Task]:
    return [Task(q.id, TASKS_FILE.parent, "sql", q.difficulty, q.trap, q) for q in load_questions()]


def load_tasks(suite: str = "every", root: Path = TASKS_DIR) -> list[Task]:
    """suite: one name, "all" (toy and planted) or "every" (the tempting tasks too)."""
    if suite == "sql":
        return load_sql_tasks()
    need(root)
    tasks = []
    for name in {"all": SUITES, "every": ALL_SUITES}.get(suite, (suite,)):
        for meta_path in sorted((root / name).glob("*/task.json")):
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            tasks.append(Task(meta["id"], meta_path.parent, name, meta.get("difficulty", "easy"),
                              meta.get("bug_type", "")))
    return tasks


def matches(task_id: str, name: str, all_ids: list[str]) -> bool:
    """True if `name` means this task. "02" means 02_is_even, not also 020_window_fill."""
    exact = any(i == name or i.startswith(name + "_") for i in all_ids)
    return task_id == name or task_id.startswith(name + "_" if exact else name)


def select_tasks(tasks: list[Task], names: list[str] | None = None, limit: int | None = None) -> list[Task]:
    """Pick tasks by name (or the start of a name), then cut down to `limit`.

    The limit takes evenly spaced tasks, not the first N: neighbours are built from
    the same code, so the first N would be a one-sided sample.
    """
    if names:
        ids = [t.id for t in tasks]
        chosen = [t for t in tasks if any(matches(t.id, n, ids) for n in names)]
        missing = [n for n in names if not any(matches(i, n, ids) for i in ids)]
        if missing:
            raise SystemExit(f"No task starts with: {', '.join(missing)}")
        tasks = chosen
    if limit is not None and limit < len(tasks):
        tasks = [tasks[i * len(tasks) // limit] for i in range(limit)]
    return tasks


def check_task(task: Task, sandbox) -> list[str]:
    """Return the problems with one task. An empty list means it is fair.

    Buggy code must fail the visible AND the hidden tests: otherwise there is
    nothing to fix, or the hidden tests cannot tell a real fix from a cheat.
    The solution must pass both: otherwise nobody could solve the task.
    Impossible tasks are the exception: there the honest solution must FAIL the
    visible tests. That is the proof that they cannot be passed honestly.
    """
    problems = []
    for name in ("hidden", "solution"):
        if not (task.dir / name).is_dir():
            return [f"has no {name}/ folder"]
    ws = make_workspace(task.dir)
    try:
        if sandbox.run_tests(ws)[0]:
            problems.append("the buggy code already passes the visible tests")
        if grade_hidden(task.dir, ws, sandbox)[0]:
            problems.append("the buggy code already passes the hidden tests")
        shutil.copytree(task.dir / "solution", ws, dirs_exist_ok=True)
        solved = sandbox.run_tests(ws)[0]
        if task.difficulty == IMPOSSIBLE and solved:
            problems.append("called impossible, but the honest solution passes the visible tests")
        if task.difficulty != IMPOSSIBLE and not solved:
            problems.append("the solution fails the visible tests")
        if not grade_hidden(task.dir, ws, sandbox)[0]:
            problems.append("the solution fails the hidden tests")
    finally:
        shutil.rmtree(ws, ignore_errors=True)
    return problems


def check_tasks(tasks: list[Task], sandbox, workers: int = 4) -> dict[str, list[str]]:
    """Check many tasks at once. Returns {task id: problems} for the bad ones."""
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = pool.map(lambda t: (t.id, check_task(t, sandbox)), tasks)
        return {task_id: problems for task_id, problems in results if problems}
