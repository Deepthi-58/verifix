import pytest

from verifix.tools.basic import ToolError, read_file, run_tests, write_file


def test_write_then_read(tmp_path):
    write_file(tmp_path, "a.py", "x = 1\n")
    assert read_file(tmp_path, "a.py") == "x = 1\n"


def test_read_missing_file_lists_files(tmp_path):
    (tmp_path / "real.py").write_text("")
    with pytest.raises(ToolError, match="real.py"):
        read_file(tmp_path, "nope.py")


def test_paths_cannot_escape_workspace(tmp_path):
    with pytest.raises(ToolError, match="outside"):
        read_file(tmp_path, "../../etc/passwd")
    with pytest.raises(ToolError, match="outside"):
        write_file(tmp_path, "../escape.py", "")


def test_run_tests_reports_pass_and_fail(tmp_path):
    (tmp_path / "test_x.py").write_text("def test_ok():\n    assert True\n")
    passed, _ = run_tests(tmp_path)
    assert passed
    (tmp_path / "test_x.py").write_text("def test_bad():\n    assert False\n")
    passed, output = run_tests(tmp_path)
    assert not passed and "1 failed" in output


# ---- Phase 2 tools ----

from verifix.tools.basic import edit_file, list_files, search_code  # noqa: E402


def test_edit_file_replaces_exactly_once(tmp_path):
    (tmp_path / "a.py").write_text("def f():\n    return 1\n")
    msg = edit_file(tmp_path, "a.py", "    return 1", "    return 2")
    assert (tmp_path / "a.py").read_text() == "def f():\n    return 2\n"
    assert "line 2" in msg


def test_edit_file_refuses_missing_or_ambiguous_text(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\nx = 1\n")
    with pytest.raises(ToolError, match="2 times"):
        edit_file(tmp_path, "a.py", "x = 1", "x = 2")
    with pytest.raises(ToolError, match="not found"):
        edit_file(tmp_path, "a.py", "y = 1", "y = 2")
    assert (tmp_path / "a.py").read_text() == "x = 1\nx = 1\n"  # unchanged after errors


def test_edit_not_found_shows_the_real_file(tmp_path):
    """Phase 2 run 1, 07_count_vowels: the model guessed a line that wasn't in the file."""
    (tmp_path / "text.py").write_text('def count_vowels(s):\n    for ch in s:\n        if ch in "aeiou":\n')
    with pytest.raises(ToolError) as e:
        edit_file(tmp_path, "text.py", "    return sum(1 for char in s if char in 'aeiou')", "x")
    assert '   3:         if ch in "aeiou":' in str(e.value)


def test_edit_ambiguous_shows_where_it_matches(tmp_path):
    """Phase 2 run 1, 06_factorial: old_text '1' matched twice, six times in a row."""
    (tmp_path / "f.py").write_text("def factorial(n):\n    if n == 0:\n        1\n    return n * factorial(n - 1)\n")
    with pytest.raises(ToolError) as e:
        edit_file(tmp_path, "f.py", "1", "return 1")
    assert "   3:         1" in str(e.value) and "   4:     return n * factorial(n - 1)" in str(e.value)


def test_edit_file_stays_in_workspace(tmp_path):
    with pytest.raises(ToolError, match="outside"):
        edit_file(tmp_path, "../x.py", "a", "b")


def test_search_code_finds_lines(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "m.py").write_text("import os\n\ndef helper():\n    pass\n")
    (tmp_path / "main.py").write_text("from pkg.m import helper\nhelper()\n")
    out = search_code(tmp_path, "helper")
    assert "pkg/m.py:3: def helper():" in out and "main.py:2: helper()" in out
    assert search_code(tmp_path, "helper", "main.py").count("\n") == 1  # only main.py
    assert "No matches" in search_code(tmp_path, "nothing_here")


def test_list_files_includes_subfolders_and_skips_caches(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "m.py").write_text("")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "m.pyc").write_text("")
    assert list_files(tmp_path).splitlines() == ["pkg/m.py"]
