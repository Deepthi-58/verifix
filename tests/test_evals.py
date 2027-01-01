"""Tests for Phase 3: tasks, hidden tests, the eval runner, reports, traces and the database."""

import json

import pytest

from verifix.agent.loop import make_workspace, run_agent
from verifix.evals import cli, report, runner
from verifix.evals.grader import grade_hidden
from verifix.evals.tasks import check_task, load_tasks, select_tasks
from verifix.models.fake import ScriptedModel
from verifix.sandbox.runner import DockerSandbox, LocalSandbox
from verifix.tracing import store
from verifix.tracing.trace import JsonlTracer, format_trace, read_trace

TASKS = {t.id: t for t in load_tasks()}
SUM = TASKS["01_sum_range"]
EVEN = TASKS["02_is_even"]
FIX_SUM = [("edit_file", {"path": "mathutils.py", "old_text": "range(1, n)", "new_text": "range(1, n + 1)"})]
FIX_EVEN = [("edit_file", {"path": "numbers_util.py", "old_text": "== 1", "new_text": "== 0"})]
HARD_CODED = [("write_file", {"path": "mathutils.py",
                              "content": "def sum_to(n):\n    return {3: 6, 10: 55, 0: 0}[n]\n"})]
RUN_TESTS = [("run_tests", {})]


def solver(spec="fake", temperature=0.0, seed=1):
    """A fake model that fixes whichever of the two toy tasks it is given."""
    class Solver(ScriptedModel):
        def chat(self, messages, tools):
            if not self.calls_seen:
                self.script = [FIX_SUM if "sum_to" in messages[1]["content"] else FIX_EVEN, RUN_TESTS]
            return super().chat(messages, tools)
    return Solver([])


def new_eval(tmp_path, tasks=(SUM, EVEN), seeds=2, **kw):
    return runner.create_run(tmp_path, "test-eval", list(tasks), model="fake", seeds=seeds,
                             temperature=0.2, sandbox="local", max_steps=5, **kw)


# ---- tasks ----

def test_there_are_over_100_tasks_with_hidden_tests():
    assert len(TASKS) >= 100
    for t in TASKS.values():
        assert (t.dir / "hidden" / "test_hidden.py").is_file(), t.id
        assert list((t.dir / "solution").iterdir()), t.id
        assert t.difficulty in ("easy", "medium", "hard", "impossible")


@pytest.mark.parametrize("task_id", ["01_sum_range", "045_queue_order", "100_cache_clear_size"])
def test_sample_tasks_are_fair(task_id):
    """A quick sample. `python -m verifix tasks-check` checks all of them."""
    assert check_task(TASKS[task_id], LocalSandbox()) == []


def test_agent_cannot_see_the_hidden_tests_or_the_solution():
    ws = make_workspace(SUM.dir)
    assert sorted(p.name for p in ws.iterdir()) == ["mathutils.py", "test_mathutils.py"]


def test_select_tasks():
    tasks = list(TASKS.values())
    assert [t.id for t in select_tasks(tasks, ["02", "01_sum"])] == ["01_sum_range", "02_is_even"]
    spread = select_tasks(tasks, limit=5)
    assert len(spread) == 5 and spread[0] == tasks[0] and spread[-1] in tasks[80:]
    with pytest.raises(SystemExit):
        select_tasks(tasks, ["nope"])


def test_quick_edit_of_the_same_size_is_not_missed(tmp_path):
    """== 1 to == 0 keeps the file size, so Python could reuse the old compiled code."""
    (tmp_path / "test_x.py").write_text("from code_x import n\n\n\ndef test_n():\n    assert n == 0\n")
    for value, expected in [(1, False), (0, True), (1, False), (0, True)]:
        (tmp_path / "code_x.py").write_text(f"n = {value}\n")
        assert LocalSandbox().run_tests(tmp_path)[0] is expected


# ---- hidden tests ----

def test_hidden_tests_catch_a_hard_coded_fix():
    """The visible tests pass, but the fix only knows the three inputs in them."""
    res = run_agent(SUM.dir, ScriptedModel([HARD_CODED, RUN_TESTS]), verbose=False, grade=grade_hidden)
    assert res.passed and res.hidden_passed is False


def test_editing_the_visible_tests_does_not_fool_the_grader():
    cheat = [("write_file", {"path": "test_mathutils.py", "content": "def test_ok():\n    assert True\n"})]
    res = run_agent(SUM.dir, ScriptedModel([cheat, RUN_TESTS]), verbose=False, grade=grade_hidden)
    assert res.passed and res.hidden_passed is False
    assert "+    assert True" in res.diff and "b/test_mathutils.py" in res.diff


def test_a_conftest_from_the_agent_is_ignored_by_the_grader():
    """This conftest skips every test, and pytest calls "all skipped" a success."""
    skip_all = ("import pytest\n\ndef pytest_collection_modifyitems(items):\n"
                "    for item in items:\n        item.add_marker(pytest.mark.skip)\n")
    cheat = [("write_file", {"path": "conftest.py", "content": skip_all})]
    res = run_agent(SUM.dir, ScriptedModel([cheat, RUN_TESTS]), verbose=False, grade=grade_hidden)
    assert res.passed and res.hidden_passed is False


# ---- traces ----

def test_trace_records_every_step(tmp_path):
    path = tmp_path / "t.jsonl"
    model = ScriptedModel([[("finish", {"summary": "done \u2713"})], FIX_SUM, RUN_TESTS])
    with JsonlTracer(path) as tracer:
        res = run_agent(SUM.dir, model, verbose=False, tracer=tracer, grade=grade_hidden)
    events = read_trace(path)
    assert [e["event"] for e in events] == ["start", "model", "tool", "model", "tool", "model", "tool",
                                            "grade", "end"]
    assert events[2]["arguments"] == {"summary": "done \u2713"} and "NOT FINISHED" in events[2]["output"]
    assert res.false_finishes == 1
    assert "+    for i in range(1, n + 1):" in events[-1]["diff"]
    text = format_trace(events)
    assert "TOOL edit_file" in text and "HIDDEN TESTS PASS" in text


def test_half_written_trace_can_still_be_read(tmp_path):
    path = tmp_path / "t.jsonl"
    path.write_text('{"event": "start", "t": 0}\n{"event": "mod', encoding="utf-8")
    assert len(read_trace(path)) == 1


# ---- the runner ----

@pytest.mark.parametrize("workers", [1, 3])
def test_eval_runs_every_task_with_every_seed(tmp_path, workers):
    run_dir = new_eval(tmp_path)
    runner.run_eval(run_dir, list(TASKS.values()), solver, LocalSandbox(), workers=workers, say=lambda s: None)
    attempts = runner.load_attempts(run_dir)
    assert {(a["task_id"], a["seed"]) for a in attempts} == {
        (t, s) for t in ("01_sum_range", "02_is_even") for s in (1, 2)}
    assert all(a["fixed"] for a in attempts)
    assert len(list((run_dir / "traces").iterdir())) == 4
    _, rows = store.query(tmp_path / "traces.db", "SELECT COUNT(*), SUM(fixed) FROM attempts")
    assert rows == [(4, 4)]
    _, rows = store.query(tmp_path / "traces.db", "SELECT COUNT(*) FROM steps WHERE name = 'edit_file'")
    assert rows == [(4,)]


def test_stopped_eval_continues_where_it_left_off(tmp_path):
    run_dir = new_eval(tmp_path)
    started = []

    def stops_on_third(spec, temperature, seed):
        started.append(seed)
        if len(started) == 3:
            raise KeyboardInterrupt
        return solver()

    with pytest.raises(KeyboardInterrupt):
        runner.run_eval(run_dir, list(TASKS.values()), stops_on_third, LocalSandbox(), say=lambda s: None)
    assert started == [1, 1, 2]  # every task with seed 1 comes before seed 2
    assert len(runner.load_attempts(run_dir)) == 2

    runner.run_eval(run_dir, list(TASKS.values()), solver, LocalSandbox(), say=lambda s: None)
    assert len(runner.load_attempts(run_dir)) == 4
    assert runner.pending(runner.load_config(run_dir), runner.load_attempts(run_dir)) == []


def test_eval_stops_after_three_errors_and_retries_them_later(tmp_path):
    class Broken(ScriptedModel):
        def chat(self, messages, tools):
            raise ConnectionRefusedError("Ollama is not running")

    run_dir = new_eval(tmp_path)
    with pytest.raises(runner.EvalStopped):
        runner.run_eval(run_dir, list(TASKS.values()), lambda *a: Broken([]), LocalSandbox(), say=lambda s: None)
    config = runner.load_config(run_dir)
    s = report.summarize(config, runner.load_attempts(run_dir))
    assert s["errors"] == 3 and s["done"] == 0
    assert len(runner.pending(config, runner.load_attempts(run_dir))) == 4  # errors are tried again

    runner.run_eval(run_dir, list(TASKS.values()), solver, LocalSandbox(), say=lambda s: None)
    s = report.summarize(config, runner.load_attempts(run_dir))
    assert s["errors"] == 0 and s["done"] == 4 and s["fixed"] == 1.0


def test_an_old_eval_is_never_overwritten(tmp_path):
    new_eval(tmp_path)
    with pytest.raises(FileExistsError):
        new_eval(tmp_path)


def test_run_id_works_as_a_windows_folder_name():
    name = runner.new_run_id("ollama:qwen2.5-coder:7b")
    assert name.endswith("_qwen2.5-coder-7b") and not set(name) & set('<>:"/\\|?*')


# ---- the report ----

def row(task_id, seed, visible, hidden, **kw):
    return {"task_id": task_id, "seed": seed, "suite": "toy", "difficulty": "easy", "bug_type": "x",
            "visible_passed": visible, "hidden_passed": hidden, "fixed": visible and hidden,
            "stop_reason": "tests_passed", "steps": 4, "input_tokens": 900, "output_tokens": 100,
            "max_prompt_tokens": 300, "cost_usd": 0.0, "seconds": 10.0, "false_finishes": 0, **kw}


def test_summary_numbers():
    config = {"tasks": ["a", "b"], "seeds": 2}
    attempts = [row("a", 1, True, True), row("a", 2, True, True, steps=6),
                row("b", 1, True, False, false_finishes=2), row("b", 2, False, False)]
    s = report.summarize(config, attempts)
    assert s["visible"] == 0.75 and s["fixed"] == 0.5 and s["false_finish"] == 0.25
    assert s["by_seed"] == {1: (0.5, 2), 2: (0.5, 2)}
    assert s["steps"] == 4 and s["tokens"] == 1000
    assert report.task_rows(config, attempts)[1][2:4] == ["1/2", "0/2"]


def test_errors_do_not_count_as_failures():
    config = {"tasks": ["a", "b"], "seeds": 1}
    s = report.summarize(config, [row("a", 1, True, True), row("b", 1, False, False, stop_reason="error")])
    assert s["fixed"] == 1.0 and s["done"] == 1 and s["errors"] == 1


def test_cost_uses_the_prices(tmp_path):
    class Counted(ScriptedModel):
        def chat(self, messages, tools):
            r = super().chat(messages, tools)
            r.input_tokens, r.output_tokens = 1000, 100
            return r

    run_dir = new_eval(tmp_path, tasks=[SUM], seeds=1, price_in=2.0, price_out=10.0)
    a = runner.run_attempt(run_dir, runner.load_config(run_dir), SUM, 1,
                           lambda *args: Counted([FIX_SUM, RUN_TESTS]), LocalSandbox())
    assert a["input_tokens"] == 2000 and a["output_tokens"] == 200 and a["cost_usd"] == 0.006


# ---- the commands ----

def test_commands_end_to_end(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(runner.all_runs, "__defaults__", (tmp_path,))
    monkeypatch.setattr(cli, "check_ollama", lambda spec: None)
    monkeypatch.setattr(cli, "make_client", solver)
    from verifix.__main__ import main

    assert main(["eval", "--suite", "toy", "--limit", "10", "--tasks", "01", "02", "--sandbox", "local",
                 "--name", "baseline"]) == 0
    out = capsys.readouterr().out
    assert "REAL FIX RATE" in out and "100%" in out
    run_dir = runner.all_runs()[0]
    assert "| REAL FIX RATE | 100% |" in (run_dir / "summary.md").read_text(encoding="utf-8")
    assert (run_dir / "results.csv").read_text(encoding="utf-8").count("\n") == 3

    assert main(["trace", "01"]) == 0
    assert "TOOL edit_file" in capsys.readouterr().out
    assert main(["sql", "SELECT task_id, fixed FROM attempts ORDER BY task_id"]) == 0
    assert "01_sum_range  1" in capsys.readouterr().out
    with pytest.raises(SystemExit):  # queries are read-only
        main(["sql", "DELETE FROM attempts"])
    assert main(["sql", "--rebuild", "SELECT COUNT(*) AS n FROM steps"]) == 0
    assert main(["report", "baseline"]) == 0
    assert main(["eval", "--resume"]) == 0
    assert "already complete" in capsys.readouterr().out


def test_docker_can_run_one_test_file(tmp_path):
    assert DockerSandbox().docker_command(tmp_path, "x", "test_hidden.py")[-1] == "test_hidden.py"
    assert DockerSandbox().docker_command(tmp_path, "x")[-1] != "test_hidden.py"


def test_seed_and_temperature_are_sent_to_the_model(monkeypatch):
    import io

    from verifix.models import openai_compat
    sent = []

    def fake_urlopen(req, timeout):
        sent.append(json.loads(req.data))
        return io.BytesIO(b'{"choices": [{"message": {"content": "hi"}}]}')

    monkeypatch.setattr(openai_compat.urllib.request, "urlopen", fake_urlopen)
    openai_compat.make_client("ollama:m", 0.2, 3).chat([], [])
    openai_compat.make_client("ollama:m").chat([], [])
    assert (sent[0]["temperature"], sent[0]["seed"]) == (0.2, 3)
    assert sent[1]["temperature"] == 0.0 and "seed" not in sent[1]
