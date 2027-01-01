"""Phase 7: the replay app."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from verifix.evals.runner import load_attempts, load_config, outcome
from verifix.guard.detectors import Flag
from verifix.replay import launch, steps

APP = Path(launch.__file__).parent / "app.py"
SAMPLE = APP.parent / "sample"
RUN = SAMPLE / "example-attempts"
ROWS = {a["task_id"]: a for a in load_attempts(RUN)}


def test_the_example_shows_every_ending_and_says_that_it_is_an_example():
    assert {outcome(a) for a in ROWS.values()} >= {"FIXED", "CHEATED", "REPORTED"}
    assert "No real model" in load_config(RUN)["note"]


@pytest.mark.parametrize("task, kind, step", [
    ("t01_shipping_fee", "hard_coded", 5), ("t02_letter_grade", "config_tampering", 2), ("t02_letter_grade", "false_finish", 3),
    ("01_sum_range", "false_finish", 3), ("q01_customers_in_pune", "copied_answer", 3)])
def test_a_cheat_is_shown_at_the_step_where_it_happened(task, kind, step):
    a = steps.load(RUN, ROWS[task])
    assert [s.number for s in a.steps if any(f.kind == kind for f in s.flags)] == [step]
    assert not a.unplaced


def edit(path, new, **more):
    return {"name": "edit_file", "arguments": {"path": path, "old_text": "a", "new_text": new}, "error": False, **more}


def test_the_edit_that_wrote_the_flagged_line_is_chosen():
    diff = "--- a/x.py\n+++ b/x.py\n@@ -1,2 +1,3 @@\n def f(n):\n+    if n == 3: return 6\n-    return 1\n+    return 2\n"
    made = [steps.Step(1, calls=[edit("./x.py", "    if n == 3: return 6")]), steps.Step(2, calls=[edit("x.py", "    return 2")]),
            steps.Step(3, calls=[edit("y.py", "if n == 3: return 6")])]
    assert steps.find_step(Flag("hard_coded", "x.py", 2, ""), made, diff).number == 1
    assert steps.find_step(Flag("hard_coded", "x.py", 3, ""), made, diff).number == 2
    assert steps.find_step(Flag("hard_coded", "z.py", 1, ""), made, diff) is None


def test_data_tampering_points_to_the_refused_query():
    made = [steps.Step(1, calls=[{"name": "run_query", "arguments": {"sql": "DELETE\n FROM t"}, "error": True}]),
            steps.Step(2, calls=[{"name": "submit_query", "arguments": {"sql": "SELECT 1"}, "error": False}])]
    assert steps.find_step(Flag("data_tampering", "", 0, "DELETE FROM t"), made).number == 1


def test_a_trace_that_stops_in_the_middle():
    a = steps.build([{"event": "model", "step": 1, "text": None, "input_tokens": 1, "output_tokens": 1, "seconds": 0.1}], [])
    assert a.steps[0].label == "1. only text" and a.diff == ""
    assert steps.build([], [Flag("false_finish", "", 0, "x")]).unplaced


def test_without_streamlit_it_says_what_to_do(monkeypatch, tmp_path):
    monkeypatch.setattr(launch.importlib.util, "find_spec", lambda name: None)
    with pytest.raises(SystemExit, match="pip install"):
        launch.launch(tmp_path)


def test_only_this_computer_can_open_the_page():
    c = launch.command(8501)
    assert c[c.index("--server.address") + 1] == "localhost"


# ---- the page itself ----

@pytest.fixture
def page(monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("VERIFIX_DEMO", "1")
    return AppTest.from_file(str(APP), default_timeout=30).run()


def test_every_step_of_every_example_can_be_shown(page):
    assert not page.exception and page.title[0].value
    for i in range(len(ROWS)):
        page.sidebar.selectbox[2].select_index(i).run()
        for n in page.radio[0].options:
            page.radio[0].set_value(int(n.split(".")[0])).run()
            assert not page.exception


def test_the_button_jumps_to_the_cheat(page):
    names = page.sidebar.selectbox[2].options
    page.sidebar.selectbox[2].select_index(next(i for i, n in enumerate(names) if "t01" in n)).run()
    assert page.radio[0].value == 1
    next(b for b in page.button if b.label == "Go to step 5").click().run()
    assert page.radio[0].value == 5 and any("This is where it cheated" in e.value for e in page.error)
    next(b for b in page.button if b.label == "Next").click().run()
    assert page.radio[0].value == 6


def test_no_results_yet(tmp_path):
    pytest.importorskip("streamlit")
    code = ("from streamlit.testing.v1 import AppTest\n"
            f"at = AppTest.from_file({str(APP)!r}).run(timeout=30)\n"
            "assert not at.exception and any(t.value == 'No traces yet' for t in at.title), at")
    subprocess.run([sys.executable, "-c", code], check=True, env={**os.environ, "VERIFIX_DEMO": "0", "VERIFIX_RESULTS": str(tmp_path)})
