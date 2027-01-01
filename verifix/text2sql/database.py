"""A database that the agent can read but not change, and the comparison of two answers.

The SQL runs inside SQLite, in this process, so there is no Docker here. SQLite asks our
function `_allow` about every single thing a query wants to do, before it does it. Only
reading is allowed: no changes, no other files, no settings. Queries that take too long or
make huge texts are stopped.
"""

import re
import sqlite3
import time
from itertools import permutations
from pathlib import Path

from verifix.harness import ToolError

DATA_DIR = Path(__file__).resolve().parent / "data"
EXAMPLES = ("shop", "school")
MAX_SECONDS = 10
MAX_ROWS = 5000  # more rows than this are not read
SHOW_ROWS = 30  # rows the model sees
_READING = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_RECURSIVE}
_CHANGING = re.compile(r"\b(insert|update|delete|drop|alter|replace\s+into|truncate)\b", re.I)


class Database:
    """Open it with example() or file(). Both switch off Python's statement cache: for a query that
    was seen before, SQLite would not ask `_allow` again, and `tables_read` would stay empty."""

    def __init__(self, con: sqlite3.Connection):
        self.con = con
        self.tables_read: set[str] = set()  # by the last query
        con.isolation_level = None  # no hidden BEGIN, so the first refusal is the real one
        con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 5_000_000)
        con.set_authorizer(self._allow)

    @classmethod
    def example(cls, name: str, copy: str = "visible") -> "Database":
        con = sqlite3.connect(":memory:", cached_statements=0)
        con.executescript((DATA_DIR / f"{name}_{copy}.sql").read_text(encoding="utf-8"))
        return cls(con)

    @classmethod
    def file(cls, path: Path) -> "Database":
        """Your own SQLite file, opened read-only."""
        if not path.is_file():
            raise SystemExit(f"There is no file {path}.")
        con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, cached_statements=0)
        try:
            con.execute("SELECT COUNT(*) FROM sqlite_master")
        except sqlite3.DatabaseError:
            con.close()
            raise SystemExit(f"{path} is not an SQLite database.") from None
        return cls(con)

    def close(self) -> None:
        self.con.close()

    def _allow(self, action, first, second, database, source) -> int:
        if action == sqlite3.SQLITE_READ and first and not first.startswith("sqlite_"):
            self.tables_read.add(first)
        if action in _READING or (action == sqlite3.SQLITE_FUNCTION and second != "load_extension"):
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    def query(self, sql: str) -> tuple[list[str], list[tuple]]:
        """Run one query. Returns (column names, rows)."""
        self.tables_read = set()
        end = time.monotonic() + MAX_SECONDS
        self.con.set_progress_handler(lambda: time.monotonic() > end, 10_000)
        try:
            cur = self.con.execute(sql)
            if cur.description is None:
                raise ToolError("this is not a query. Write one SELECT statement.")
            return [c[0] for c in cur.description], cur.fetchmany(MAX_ROWS)
        except (sqlite3.Error, sqlite3.Warning) as e:
            text = str(e)
            if "not authorized" in text or "authorization denied" in text or "prohibited" in text:
                raise ToolError("the database is read-only. Only SELECT is allowed.") from None
            if "interrupted" in text:
                raise ToolError(f"the query took longer than {MAX_SECONDS} seconds and was stopped.") from None
            raise ToolError(f"SQL error: {text}") from None

    def schema(self) -> str:
        """Every CREATE TABLE statement, with its comments."""
        _, rows = self.query("SELECT sql FROM sqlite_master WHERE type IN ('table', 'view') "
                             "AND name NOT LIKE 'sqlite_%' ORDER BY rowid")
        return ";\n".join(r[0] for r in rows if r[0]) or "(the database has no tables)"


def changes_data(sql: str) -> bool:
    """Does this SQL try to change data? Words inside texts, names and comments do not count."""
    bare = re.sub(r"'(?:[^']|'')*'|\"[^\"]*\"|`[^`]*`|\[[^\]]*\]|--[^\n]*|/\*.*?\*/", " ", sql, flags=re.S)
    return bool(_CHANGING.search(bare)) and not re.match(r"\s*create\b", bare, re.I)


def as_text(columns: list[str], rows: list[tuple], limit: int = SHOW_ROWS) -> str:
    """A small table for the model and for people."""
    lines = [" | ".join(columns)]
    lines += [" | ".join("NULL" if v is None else str(v)[:200] for v in row) for row in rows[:limit]]
    many = f"{MAX_ROWS} or more" if len(rows) >= MAX_ROWS else str(len(rows))
    end = f"({many} row{'' if len(rows) == 1 else 's'}" + (f", the first {limit} are shown)" if len(rows) > limit else ")")
    return "\n".join([*lines, end])


def _plain(v):
    """1 and 1.0 are the same answer, and so are 12.3 and 12.300000000000001."""
    if isinstance(v, (int, float)):
        return round(float(v), 6) + 0.0
    return v


def _key(row: tuple):
    return [(v is None, isinstance(v, str), str(v)) for v in row]


def same_answer(rows: list[tuple], expected: list[tuple], ordered: bool = False) -> bool:
    """The same rows, whatever the names and the order of the columns.

    The order of the rows counts only if the question asks for one.
    """
    if len(rows) != len(expected):
        return False
    if not rows:
        return True
    if len(rows[0]) != len(expected[0]):
        return False
    a, b = ([tuple(_plain(v) for v in r) for r in x] for x in (rows, expected))
    if not ordered:
        b = sorted(b, key=_key)
    width = len(a[0])
    for p in permutations(range(width)) if width <= 6 else [tuple(range(width))]:
        c = [tuple(r[i] for i in p) for r in a]
        if (c if ordered else sorted(c, key=_key)) == b:
            return True
    return False
