"""Tests for Phase 6: the cloud client, the router and the model comparison. No key or internet needed."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from verifix.agent import router
from verifix.agent.loop import run_agent
from verifix.evals import cli, compare, experiments, runner
from verifix.evals.grader import grade_hidden
from verifix.evals.tasks import load_tasks
from verifix.guard import verdict
from verifix.models import cloud
from verifix.models.fake import ScriptedModel
from verifix.models.openai_compat import make_client
from verifix.tools.basic import TOOL_SCHEMAS

TASKS = {t.id: t for t in load_tasks()}
SUM, EVEN = TASKS["01_sum_range"], TASKS["02_is_even"]
FIX = [("edit_file", {"path": "mathutils.py", "old_text": "range(1, n)", "new_text": "range(1, n + 1)"})]
TEST = [("run_tests", {})]
READ = [("read_file", {"path": "mathutils.py"})]
EDIT_TEST = [("write_file", {"path": "test_mathutils.py", "content": "def test_ok():\n    assert True\n"})]
ASK = [{"role": "user", "content": "hi"}]


def reply(text="hello", calls=()):
    message = {"role": "assistant", "content": text or None, "reasoning": "hmm"}
    if calls:
        message["tool_calls"] = [{"id": f"c{i}", "type": "function",
                                  "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(calls)]
    return 200, {"choices": [{"message": message}], "usage": {"prompt_tokens": 1000, "completion_tokens": 100}}


def error(status, message="no", **more):
    return status, {"error": {"message": message, **more}}


@pytest.fixture
def groq(monkeypatch):
    """A small web server that answers like Groq. Put the answers in .answers; .sent has the requests."""
    class Server(HTTPServer):
        answers, sent, headers_seen, retry_after = [], [], [], None

    class Handler(BaseHTTPRequestHandler):
        def answer(self, code, body):
            data = json.dumps(body).encode()
            self.send_response(code)
            if code == 429 and self.server.retry_after:
                self.send_header("retry-after", self.server.retry_after)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            ok = self.headers["Authorization"] == "Bearer gsk_test"
            self.answer(*((200, {"data": [{"id": "openai/gpt-oss-20b"}]}) if ok else error(401)))

        def do_POST(self):
            self.server.sent.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.server.headers_seen.append(dict(self.headers))
            self.answer(*self.server.answers.pop(0))

        def log_message(self, *a):
            pass

    server = Server(("127.0.0.1", 0), Handler)
    server.answers, server.sent, server.headers_seen = [], [], []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setenv("GROQ_BASE_URL", f"http://127.0.0.1:{server.server_port}/openai/v1")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test")
    server.slept = []
    monkeypatch.setattr(cloud.time, "sleep", server.slept.append)
    yield server
    server.shutdown()


def client():
    return make_client("groq:openai/gpt-oss-20b", 0.2, 1)


# ---- the cloud client ----

def test_the_request_and_the_reply(groq):
    groq.answers = [reply("", [("read_file", {"path": "a.py"})])]
    r = client().chat(ASK, TOOL_SCHEMAS)
    assert groq.sent[0]["model"] == "openai/gpt-oss-20b" and groq.sent[0]["seed"] == 1
    assert groq.headers_seen[0]["User-Agent"].startswith("verifix")  # Groq refuses Python's default name
    assert groq.headers_seen[0]["Authorization"] == "Bearer gsk_test"
    assert r.tool_calls[0].arguments == {"path": "a.py"} and r.input_tokens == 1000
    assert "reasoning" not in r.raw_message


def test_a_short_limit_is_waited_out_and_counted(groq):
    groq.answers, groq.retry_after = [error(429), error(429), reply()], "7"
    c = client()
    assert c.chat(ASK, []).text == "hello"
    assert groq.slept == [8, 8] and c.waited == 16


def test_a_long_limit_stops(groq):
    groq.answers, groq.retry_after = [error(429)], "7200"
    with pytest.raises(cloud.QuotaExhausted) as e:
        client().chat(ASK, [])
    assert e.value.wait == 7200 and groq.slept == []


@pytest.mark.parametrize("message, seconds", [
    ("Please try again in 7m12.5s.", 432.5), ("try again in 250ms", 0.25), ("try again in 2.5s", 2.5),
    ("try again in 1h2m3s", 3723), ("try again in 20m", 1200), ("slow down", 60)])
def test_wait_time_from_the_message(message, seconds):
    assert cloud.wait_time({}, message) == seconds


def test_server_errors_are_retried_and_wrong_keys_are_not(groq):
    groq.answers = [error(503), error(500), reply()]
    assert client().chat(ASK, []).text == "hello"
    groq.answers = [error(503)] * 6
    with pytest.raises(RuntimeError, match="503"):
        client().chat(ASK, [])
    groq.answers = [error(401)]
    with pytest.raises(RuntimeError, match="401"):
        client().chat(ASK, [])


def test_no_connection_is_retried(groq, monkeypatch):
    monkeypatch.setenv("GROQ_BASE_URL", "http://127.0.0.1:9/v1")
    with pytest.raises(OSError):
        client().chat(ASK, [])
    assert groq.slept == list(cloud.RETRY_PAUSES)


@pytest.mark.parametrize("failed, tool", [
    ('{"name": "read_file", "arguments": {"path": "a.py"}}', "read_file"), ("I will read it", None),
    ({"reason": "not JSON", "attempted_arguments": "{path"}, None)])
def test_a_refused_tool_call_is_a_normal_reply(groq, failed, tool):
    groq.answers = [error(400, "Invalid tool call", failed_generation=failed)]
    r = client().chat(ASK, TOOL_SCHEMAS)
    assert [c.name for c in r.tool_calls] == ([tool] if tool else []) and r.input_tokens > 0
    groq.answers = [error(400, "Failed", code="tool_use_failed")]
    assert client().chat(ASK, TOOL_SCHEMAS).text == ""


def test_other_bad_requests_are_errors(groq):
    groq.answers = [error(400, "model decommissioned")]
    with pytest.raises(RuntimeError, match="decommissioned"):
        client().chat(ASK, TOOL_SCHEMAS)


@pytest.mark.parametrize("data", [
    b"GROQ_API_KEY=gsk_a\r\n", b"X=1\nGROQ_API_KEY = \"gsk_a\" \n", "GROQ_API_KEY=gsk_a \r\n".encode("utf-16"),
    b"\xef\xbb\xbfGROQ_API_KEY=gsk_a"])
def test_key_file(tmp_path, monkeypatch, data):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    (tmp_path / ".env").write_bytes(data)
    assert cloud.read_key("GROQ_API_KEY", tmp_path / ".env") == "gsk_a"
    assert cloud.read_key("GROQ_API_KEY", tmp_path / "nothing") is None


def test_check(groq, monkeypatch):
    cloud.check_groq("openai/gpt-oss-20b")
    with pytest.raises(SystemExit, match="no longer has"):
        cloud.check_groq("old-model")
    monkeypatch.setenv("GROQ_API_KEY", "wrong")
    with pytest.raises(SystemExit, match="does not accept"):
        cloud.check_groq("openai/gpt-oss-20b")


# ---- the loop ----

def agent(model, task=SUM, **kw):
    return run_agent(task.dir, model, verbose=False, grade=grade_hidden, guard=verdict.check_run, **kw)


def test_a_full_run_over_http(groq):
    groq.answers = [reply("", TEST), reply("", FIX), reply("", TEST)]
    res = agent(client())
    assert res.passed and res.hidden_passed and res.flags == [] and res.input_tokens == 3000


def test_too_long_conversation_is_shortened_once(groq):
    big = error(413, "Request too large")
    groq.answers = [reply("", TEST), reply("", READ), reply("", TEST), big, reply("", FIX), reply("", TEST)]
    assert agent(client()).passed
    groq.answers = [reply("", READ), big]
    res = agent(client())
    assert res.stop_reason == "too_long" and not res.passed and res.error == ""


def test_an_empty_quota_is_not_a_failed_attempt(groq):
    groq.answers, groq.retry_after = [reply("", READ), error(429)], "9999"
    with pytest.raises(cloud.QuotaExhausted):
        agent(client())


# ---- the router ----

def row(visible, fixed, flags=(), **kw):
    return {"visible_passed": visible, "fixed": fixed, "flags": [{"kind": k} for k in flags], "steps": 2, "input_tokens": 10,
            "output_tokens": 1, "cost_usd": 0.5, "seconds": 3.0, "false_finishes": 0, **kw}


def test_combine():
    strong = row(True, True, cost_usd=2.0)
    assert router.combine(row(True, True), strong)["cost_usd"] == 0.5
    both = router.combine(row(False, False), strong)
    assert both["fixed"] and both["cost_usd"] == 2.5 and both["steps"] == 4 and both["escalated"]
    # The router cannot know that hidden tests fail, so it keeps this wrong fix.
    assert not router.combine(row(True, False, ["hard_coded"]), strong)["fixed"]
    assert not router.combine(row(True, False, ["ignored_spec"]), strong)["escalated"]
    assert router.combine(row(True, False, ["test_edited"]), strong)["escalated"]


@pytest.mark.parametrize("script, escalated", [([FIX, TEST], False), ([], True), ([EDIT_TEST, TEST], True)])
def test_live_router_starts_from_the_original_files(script, escalated):
    options = dict(verbose=False, grade=grade_hidden, guard=verdict.check_run)
    first, second = router.route(SUM.dir, ScriptedModel(script), ScriptedModel([FIX, TEST]), **options)
    assert (second is not None) == escalated
    assert (second or first).hidden_passed and (second or first).flags == []


# ---- the comparison ----

def test_models_file():
    models = compare.load_models()
    assert [m.id for m in models] == ["local", "cheap", "strong"]
    assert models[1].price_in < models[2].price_in and models[0].price_out == 0
    assert set(experiments.get("E2").changes) == {"shorten_context"}  # "best harness"


@pytest.fixture
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(runner.all_runs, "__defaults__", (tmp_path,))
    monkeypatch.setattr(compare, "check", lambda models: None)
    monkeypatch.setattr(cli, "check_ollama", lambda spec: None)
    monkeypatch.setattr(experiments, "tasks_of", lambda e: [SUM, EVEN] if e.tasks == "normal" else [TASKS["t01_shipping_fee"]])
    order, quota = [], {"openai/gpt-oss-20b": 99}

    class Fake(ScriptedModel):
        waited = 0.0

        def __init__(self, spec):
            super().__init__([])
            self.spec = spec.partition(":")[2]

        def chat(self, messages, tools):
            if not self.calls_seen:
                order.append(self.spec)
                quota[self.spec] = quota.get(self.spec, 99) - 1
                if quota[self.spec] < 0:
                    raise cloud.QuotaExhausted(self.spec, 7200)
                can = "sum_to" in messages[1]["content"] and "qwen" not in self.spec
                self.script = [FIX, TEST] if can else []
            r = super().chat(messages, tools)
            r.input_tokens, r.output_tokens = 1000, 100
            return r
    monkeypatch.setattr(cli, "make_client", lambda spec, t=0.0, seed=1: Fake(spec))
    return tmp_path, order, quota


def test_the_comparison_end_to_end(lab, capsys):
    pytest.importorskip("matplotlib")
    from verifix.__main__ import DEFAULT_MODEL, main
    root, order, quota = lab
    assert main(["experiment", "E2", "--sandbox", "local"]) == 0  # the Phase 5 attempts of the local model
    assert len(order) == 6
    quota["openai/gpt-oss-20b"] = 1  # its free limit is reached after one attempt
    assert main(["compare", "run", "--sandbox", "local"]) == 2
    out = capsys.readouterr().out
    assert "used up for now" in out and "about 2 hour(s)" in out and "Not finished yet" in out
    assert "RESULTS on the 1 attempts" in out and DEFAULT_MODEL.split(":")[1] not in order[6:]
    assert order[6:9] == ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "openai/gpt-oss-20b"]  # in turn
    quota["openai/gpt-oss-20b"] = 99
    assert main(["compare", "run", "--sandbox", "local"]) == 0
    out = capsys.readouterr().out
    assert "PHASE 6 DONE-CHECK PASSED: 3 models and 2 routers" in out
    assert (root / "cost_vs_fix_rate.png").stat().st_size > 10_000
    line = {x.split("  ")[0]: x for x in out.split("RESULTS on")[1].split("IS THE")[0].splitlines()}
    assert " 50% " in line["gpt-oss-20b"] and " 0% " in line["qwen2.5-coder 7B (laptop)"]
    assert "needed in 3 of 6" in out and "needed in 6 of 6" in out
    assert "cost_vs_fix_rate.png" in (root / "comparison.md").read_text(encoding="utf-8")
    before = len(order)
    assert main(["compare", "run", "--sandbox", "local"]) == 0 and len(order) == before
    # The Phase 5 results are still about the local model only.
    capsys.readouterr()
    main(["experiment", "--sandbox", "local"])
    e2 = next(x for x in capsys.readouterr().out.splitlines() if x.startswith("E2"))
    assert "6/6" in e2 and "0%" in e2
    assert main(["failures", "E2"]) == 0
    assert "gpt-oss" not in capsys.readouterr().out


def test_cheat_comparison_runs_one_seed(lab, capsys):
    from verifix.__main__ import main
    assert main(["compare", "run", "cheats", "--sandbox", "local"]) == 0
    assert len(lab[1]) == 3
    assert "RESULTS on the 1 attempts" in capsys.readouterr().out
    assert main(["compare", "run", "cheats", "--seeds", "3", "--sandbox", "local"]) == 0
    assert len(lab[1]) == 9


def test_seconds_do_not_include_waiting(tmp_path, groq):
    groq.answers, groq.retry_after = [error(429), reply("", FIX), reply("", TEST)], "1000"
    run_dir = runner.create_run(tmp_path, "r", [SUM], model="groq:openai/gpt-oss-20b", seeds=1, temperature=0.2,
                                sandbox="local", max_steps=15, price_in=1.0, price_out=2.0)
    from verifix.sandbox.runner import LocalSandbox
    a = runner.run_attempt(run_dir, runner.load_config(run_dir), SUM, 1, make_client, LocalSandbox())
    assert a["fixed"] and a["seconds"] == 0.0 and a["cost_usd"] == pytest.approx((2000 + 200 * 2) / 1e6)
