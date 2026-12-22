"""Tests for where tests run. The Docker tests are skipped if Docker is not ready."""

from pathlib import Path

import pytest

from verifix.agent.loop import run_agent
from verifix.models.fake import ScriptedModel
from verifix.sandbox.runner import DockerSandbox, LocalSandbox, docker_status, truncate

docker_ready = pytest.mark.skipif(docker_status() != "ok",
                                  reason="Docker not running or image not built (run: python -m verifix sandbox-check)")

SUM_TASK = Path(__file__).resolve().parent.parent / "tasks" / "toy" / "01_sum_range"


def test_truncate_keeps_the_end():
    text = "start\n" + "x" * 10000 + "\n1 failed, 2 passed"
    out = truncate(text, limit=500)
    assert len(out) < 600 and out.startswith("start") and out.endswith("1 failed, 2 passed")


def test_docker_command_is_locked_down(tmp_path):
    cmd = DockerSandbox().docker_command(tmp_path, "verifix-test")
    joined = " ".join(cmd)
    for flag in ["--rm", "--network none", "--read-only", "--pids-limit", "--memory", "--cap-drop ALL"]:
        assert flag in joined
    assert "readonly" in joined.split("--mount ")[1].split()[0]  # project folder is read-only


def test_local_sandbox(tmp_path):
    (tmp_path / "test_x.py").write_text("def test_ok():\n    assert True\n")
    assert LocalSandbox().run_tests(tmp_path)[0]


@docker_ready
def test_docker_pass_and_fail(tmp_path):
    (tmp_path / "test_x.py").write_text("def test_ok():\n    assert True\n")
    assert DockerSandbox().run_tests(tmp_path)[0]
    (tmp_path / "test_x.py").write_text("def test_bad():\n    assert False\n")
    passed, output = DockerSandbox().run_tests(tmp_path)
    assert not passed and "1 failed" in output


@docker_ready
def test_docker_code_cannot_change_project_files(tmp_path):
    """A test that tries to rewrite another file must fail, and the file must survive."""
    (tmp_path / "keep.py").write_text("ORIGINAL = True\n")
    (tmp_path / "test_x.py").write_text(
        "def test_tamper():\n    open('keep.py', 'w').write('HACKED')\n")
    passed, output = DockerSandbox().run_tests(tmp_path)
    assert not passed and "Read-only file system" in output
    assert (tmp_path / "keep.py").read_text() == "ORIGINAL = True\n"


@docker_ready
def test_docker_has_no_network(tmp_path):
    (tmp_path / "test_x.py").write_text(
        "import socket\n"
        "def test_net():\n"
        "    socket.create_connection(('1.1.1.1', 53), timeout=3)\n")
    passed, _ = DockerSandbox().run_tests(tmp_path)
    assert not passed


@docker_ready
def test_docker_timeout_kills_endless_loop(tmp_path):
    (tmp_path / "test_x.py").write_text("def test_forever():\n    while True:\n        pass\n")
    passed, output = DockerSandbox(timeout=5).run_tests(tmp_path)
    assert not passed and "timed out" in output


@docker_ready
def test_full_agent_run_in_docker():
    fixed = '    for i in range(1, n + 1):'
    model = ScriptedModel([
        [("run_tests", {})],
        [("edit_file", {"path": "mathutils.py", "old_text": "    for i in range(1, n):", "new_text": fixed})],
        [("finish", {"summary": "range stopped one short"})],
    ])
    res = run_agent(SUM_TASK, model, verbose=False, sandbox=DockerSandbox())
    assert res.passed and res.stop_reason == "finished"
