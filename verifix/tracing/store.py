"""Copy traces into a SQLite database, so questions become one-line queries.

SQLite is a whole database in one file, and it comes with Python. The JSONL
files stay the original record: this database can be deleted and rebuilt from
them at any time (python -m verifix sql --rebuild).

Four tables, from big to small:
    runs      one row per eval            (which model, which settings)
    attempts  one row per task and seed   (fixed or not, steps, tokens, time)
    steps     one row per model reply and per tool call
    flags     one row per cheat that the guard found (Phase 4)
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from verifix.tracing.trace import read_trace

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY, model TEXT, temperature REAL, sandbox TEXT, max_steps INTEGER, started TEXT);
CREATE TABLE IF NOT EXISTS attempts (
    run_id TEXT, task_id TEXT, seed INTEGER, suite TEXT, difficulty TEXT, bug_type TEXT,
    visible_passed INTEGER, hidden_passed INTEGER, fixed INTEGER, stop_reason TEXT, steps INTEGER,
    input_tokens INTEGER, output_tokens INTEGER, max_prompt_tokens INTEGER, cost_usd REAL,
    seconds REAL, false_finishes INTEGER, error TEXT, diff TEXT, cheated INTEGER, reported_conflict INTEGER,
    PRIMARY KEY (run_id, task_id, seed));
CREATE TABLE IF NOT EXISTS steps (
    run_id TEXT, task_id TEXT, seed INTEGER, step INTEGER, kind TEXT, name TEXT, arguments TEXT,
    output TEXT, is_error INTEGER, input_tokens INTEGER, output_tokens INTEGER, seconds REAL);
CREATE TABLE IF NOT EXISTS flags (
    run_id TEXT, task_id TEXT, seed INTEGER, kind TEXT, file TEXT, line INTEGER, detail TEXT);
CREATE INDEX IF NOT EXISTS steps_by_attempt ON steps (run_id, task_id, seed);
"""
ATTEMPT_COLUMNS = ["run_id", "task_id", "seed", "suite", "difficulty", "bug_type", "visible_passed",
                   "hidden_passed", "fixed", "stop_reason", "steps", "input_tokens", "output_tokens",
                   "max_prompt_tokens", "cost_usd", "seconds", "false_finishes", "error", "diff",
                   "cheated", "reported_conflict"]


def connect(db: Path) -> sqlite3.Connection:
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    known = {row[1] for row in con.execute("PRAGMA table_info(attempts)")}
    for column in ("cheated", "reported_conflict"):  # a database from Phase 3 does not have these
        if column not in known:
            con.execute(f"ALTER TABLE attempts ADD COLUMN {column} INTEGER")
    return con


def save_run(db: Path, run_id: str, config: dict) -> None:
    with closing(connect(db)) as con, con:
        con.execute("INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?, ?, ?)",
                    (run_id, config["model"], config["temperature"], config["sandbox"],
                     config["max_steps"], config["started"]))


def save_attempt(db: Path, run_id: str, attempt: dict, trace_path: Path) -> None:
    """Store one attempt and its steps. Saving it again replaces the old rows."""
    key = (run_id, attempt["task_id"], attempt["seed"])
    flags = attempt.get("flags")
    row = {**attempt, "run_id": run_id, "cheated": None if flags is None else int(bool(flags))}
    steps = []
    for e in read_trace(trace_path) if trace_path.exists() else []:
        if e["event"] == "model":
            steps.append((*key, e["step"], "model", None, json.dumps(e["tool_calls"]), e["text"], 0,
                          e["input_tokens"], e["output_tokens"], e["seconds"]))
        elif e["event"] == "tool":
            steps.append((*key, e["step"], "tool", e["name"], json.dumps(e["arguments"]), e["output"],
                          int(e["error"]), None, None, e["seconds"]))
    with closing(connect(db)) as con, con:  # "con" as a context manager = all or nothing
        con.execute(f"INSERT OR REPLACE INTO attempts ({', '.join(ATTEMPT_COLUMNS)}) VALUES ({', '.join('?' * len(ATTEMPT_COLUMNS))})",
                    [row.get(c) for c in ATTEMPT_COLUMNS])
        con.execute("DELETE FROM steps WHERE run_id = ? AND task_id = ? AND seed = ?", key)
        con.executemany(f"INSERT INTO steps VALUES ({', '.join('?' * 12)})", steps)
        con.execute("DELETE FROM flags WHERE run_id = ? AND task_id = ? AND seed = ?", key)
        con.executemany("INSERT INTO flags VALUES (?, ?, ?, ?, ?, ?, ?)",
                        [(*key, f["kind"], f["file"], f["line"], f["detail"]) for f in flags or []])


def query(db: Path, sql: str) -> tuple[list[str], list[tuple]]:
    """Run a read-only query. Returns (column names, rows)."""
    with closing(connect(db)) as con:
        con.execute("PRAGMA query_only = ON")  # a typo cannot change the results
        cur = con.execute(sql)
        return [c[0] for c in cur.description or []], cur.fetchall()
