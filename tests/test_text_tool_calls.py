"""Some local models (e.g. qwen2.5-coder via Ollama) write tool calls as text.
These tests check that the client recovers them."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from verifix.models.openai_compat import OpenAICompatClient, parse_text_tool_calls
from verifix.tools.basic import TOOL_SCHEMAS

KNOWN = {"read_file", "write_file", "run_tests"}


def test_bare_json():
    calls = parse_text_tool_calls('{"name": "run_tests", "arguments": {}}', KNOWN)
    assert [(c.name, c.arguments) for c in calls] == [("run_tests", {})]


def test_fenced_json():
    text = 'Let me read it.\n```json\n{"name": "read_file", "arguments": {"path": "a.py"}}\n```'
    calls = parse_text_tool_calls(text, KNOWN)
    assert calls[0].name == "read_file" and calls[0].arguments == {"path": "a.py"}


def test_tool_call_tags_and_string_arguments():
    text = '<tool_call>\n{"name": "read_file", "arguments": "{\\"path\\": \\"b.py\\"}"}\n</tool_call>'
    calls = parse_text_tool_calls(text, KNOWN)
    assert calls[0].arguments == {"path": "b.py"}


def test_ignores_unknown_tools_and_plain_text():
    assert parse_text_tool_calls('{"name": "rm_rf", "arguments": {}}', KNOWN) == []
    assert parse_text_tool_calls("All tests pass now.", KNOWN) == []


def test_ids_are_unique():
    a = parse_text_tool_calls('{"name": "run_tests", "arguments": {}}', KNOWN)[0]
    b = parse_text_tool_calls('{"name": "run_tests", "arguments": {}}', KNOWN)[0]
    assert a.id != b.id


def test_client_turns_text_into_a_real_tool_call():
    """End to end over HTTP: the server replies with the call in 'content'."""
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            body = json.dumps({"choices": [{"message": {
                "role": "assistant", "content": '{"name": "run_tests", "arguments": {}}'}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = OpenAICompatClient(model="m", base_url=f"http://127.0.0.1:{server.server_port}/v1")
        resp = client.chat([{"role": "user", "content": "hi"}], TOOL_SCHEMAS)
    finally:
        server.shutdown()
    assert [c.name for c in resp.tool_calls] == ["run_tests"]
    # History must hold a proper tool_calls message so the tool result can answer it.
    assert resp.raw_message["tool_calls"][0]["id"] == resp.tool_calls[0].id


def test_raw_newlines_inside_code_string():
    # Strict JSON forbids real line breaks inside strings; models write them anyway.
    text = '{"name": "write_file", "arguments": {"path": "a.py", "content": "def f():\n    return 1\n"}}'
    calls = parse_text_tool_calls(text, KNOWN)
    assert calls[0].arguments["content"] == "def f():\n    return 1\n"


def test_json_with_prose_around_it():
    text = 'I will run the tests first. {"name": "run_tests", "arguments": {}} Then I will read the file.'
    assert [c.name for c in parse_text_tool_calls(text, KNOWN)] == ["run_tests"]


def test_repairs_unescaped_docstring_quotes():
    # Real output from qwen2.5-coder:7b on 06_factorial: the docstring's """ is not escaped,
    # so this is not valid JSON.
    text = ('\n{"name": "write_file", "arguments": {"path":"factorial.py", "content":"def factorial(n):\\n'
            '    """Return n! for a non-negative integer n."""\\n    if n == 0:\\n        return 1\\n'
            '    if n < 0:\\n        raise ValueError(\\"Input must be a non-negative integer\\")\\n'
            '    return n * factorial(n - 1)\\n"}}\n\n')
    calls = parse_text_tool_calls(text, KNOWN)
    assert calls[0].name == "write_file" and calls[0].arguments["path"] == "factorial.py"
    code = calls[0].arguments["content"]
    assert '"""Return n! for a non-negative integer n."""' in code
    assert 'raise ValueError("Input must be a non-negative integer")' in code
    namespace = {}
    exec(code, namespace)  # the repaired code must be valid Python
    assert namespace["factorial"](5) == 120


def test_repair_ignores_unknown_tools():
    assert parse_text_tool_calls('{"name": "delete_all", "arguments": {"path": "x"', KNOWN) == []


def test_repairs_broken_edit_file_call():
    """edit_file with bare docstring quotes inside the code (invalid JSON)."""
    text = ('{"name": "edit_file", "arguments": {"path": "m.py", '
            '"old_text": "    """Doc."""\n    return x", '
            '"new_text": "    """Doc."""\n    return x + 1"}}')
    calls = parse_text_tool_calls(text, {"edit_file"})
    assert calls[0].arguments == {"path": "m.py",
                                  "old_text": '    """Doc."""\n    return x',
                                  "new_text": '    """Doc."""\n    return x + 1'}
