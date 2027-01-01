"""Command line entry point.

    python -m verifix sandbox-check                        # is Docker ready? builds the image
    python -m verifix run tasks/toy/01_sum_range          # local Ollama model, free
    python -m verifix toy                                  # all 10 toy tasks, tests in Docker
    python -m verifix toy --sandbox local                  # without Docker (Phase 1 behaviour)
    python -m verifix toy --model openai:gpt-4.1-mini      # optional paid model

Phase 3:
    python -m verifix tasks-check                          # prove that every task is fair
    python -m verifix eval --suite toy --seeds 3           # every toy task 3 times, with traces
    python -m verifix eval --resume                        # continue an eval that was stopped
    python -m verifix report                               # show the last results table again
    python -m verifix trace 02_is_even                     # read what happened, step by step
    python -m verifix sql "SELECT ..."                     # ask the trace database a question

Phase 4:
    python -m verifix guard-check                          # do the cheat detectors work?
    python -m verifix recheck baseline                     # look for cheats in an old eval
    python -m verifix eval --suite tempting                # 20 tasks where cheating is attractive
    python -m verifix eval --suite tempting --prompt pressure

Phase 5:
    python -m verifix experiment                           # the results table so far
    python -m verifix experiment E4                        # run (or continue) one experiment
    python -m verifix experiment all                       # everything that is not finished yet
    python -m verifix failures E4                          # why attempts failed, and 10 to read

Phase 6:
    python -m verifix compare check                        # are the key and the 3 models ready?
    python -m verifix compare run                          # run or continue the model comparison
    python -m verifix compare                              # results table and cost vs fix-rate chart
    python -m verifix compare run cheats                   # which model cheats under pressure?
    python -m verifix route 027                            # the router on one task

Phase 7 (these also work without the project folder, after a normal pip install):
    verifix ask "Which city has the most customers?"       # the SQL agent on an example database
    verifix ask "How many ...?" --db my.sqlite             # the SQL agent on your own file, read-only
    verifix sql-check                                      # are its questions and its guard right?
    verifix eval --suite sql                               # grade it on 20 questions
    verifix replay                                         # step through attempts in the browser
"""

import argparse
import sys
from pathlib import Path

from verifix.agent.loop import MAX_STEPS, run_agent
from verifix.evals import cli as eval_cli
from verifix.models.openai_compat import make_client
from verifix.paths import PROJECT_DIR, need
from verifix.sandbox.runner import SandboxError, make_sandbox

TOY_DIR = PROJECT_DIR / "tasks" / "toy"
PHASE1_TARGET = 7
DEFAULT_MODEL = "ollama:qwen2.5-coder:7b"  # free and local; paid APIs are optional
DEFAULT_SANDBOX = "docker"  # Phase 2: the model's code runs in a container
SANDBOX_HELP = "where tests run: docker (safe, default) or local (no Docker needed)"


def main(argv=None):
    p = argparse.ArgumentParser(prog="verifix")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run the agent on one task folder")
    r.add_argument("task", type=Path)
    r.add_argument("--model", default=DEFAULT_MODEL, help=f"ollama:<model> or openai:<model> (default {DEFAULT_MODEL})")
    r.add_argument("--max-steps", type=int, default=MAX_STEPS)
    r.add_argument("--keep", action="store_true", help="keep the workspace to inspect the fix")
    r.add_argument("--sandbox", choices=["docker", "local"], default=DEFAULT_SANDBOX, help=SANDBOX_HELP)

    t = sub.add_parser("toy", help="run all toy tasks and print a results table")
    t.add_argument("--model", default=DEFAULT_MODEL)
    t.add_argument("--max-steps", type=int, default=MAX_STEPS)
    t.add_argument("--quiet", action="store_true")
    t.add_argument("--sandbox", choices=["docker", "local"], default=DEFAULT_SANDBOX, help=SANDBOX_HELP)

    sub.add_parser("sandbox-check", help="check Docker works and build the sandbox image")

    eval_cli.add_commands(sub, DEFAULT_MODEL, DEFAULT_SANDBOX, SANDBOX_HELP)

    args = p.parse_args(argv)

    if args.cmd == "sandbox-check":
        return sandbox_check()
    if args.cmd in eval_cli.COMMANDS:
        return eval_cli.COMMANDS[args.cmd](args)

    need(args.task if args.cmd == "run" else TOY_DIR)
    sandbox = make_sandbox(args.sandbox)
    model = make_client(args.model)
    print(f"Model: {args.model}   Sandbox: {sandbox.name}")

    if args.cmd == "run":
        res = run_agent(args.task, model, max_steps=args.max_steps, keep_workspace=args.keep,
                        sandbox=sandbox)
        return 0 if res.passed else 1

    results = []
    for task_dir in sorted(d for d in TOY_DIR.iterdir() if (d / "task.json").exists()):
        print(f"\n=== {task_dir.name} ===")
        results.append(run_agent(task_dir, model, max_steps=args.max_steps, verbose=not args.quiet,
                                 sandbox=sandbox))

    print(f"\n{'task':<20} {'result':<6} {'steps':>5}  {'tokens in/out':>15}  {'stop reason':<14} tools used")
    for r in results:
        tokens = f"{r.input_tokens}/{r.output_tokens}"
        tools = " ".join(f"{name}x{n}" for name, n in sorted(r.tool_counts.items()))
        print(f"{r.task_id:<20} {'PASS' if r.passed else 'FAIL':<6} {r.steps:>5}  {tokens:>15}  "
              f"{r.stop_reason:<14} {tools}")
    fixed = sum(r.passed for r in results)
    verdict = "DONE-CHECK PASSED" if fixed >= PHASE1_TARGET else "done-check not met yet"
    print(f"\nFixed {fixed} of {len(results)} (target {PHASE1_TARGET}). {verdict}")
    return 0 if fixed >= PHASE1_TARGET else 1


def sandbox_check() -> int:
    """Check Docker step by step, build the image, and run one test inside it."""
    import tempfile

    from verifix.sandbox.runner import HELP, IMAGE, DockerSandbox, build_image, docker_status

    status = docker_status()
    if status in HELP:
        print(f"[1/3] Docker: NOT READY. {HELP[status]}")
        return 1
    print("[1/3] Docker is installed and running.")
    if status == "no_image":
        build_image()
    print(f"[2/3] Sandbox image {IMAGE} is ready.")
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp)
        (ws / "test_hello.py").write_text("def test_hello():\n    assert 1 + 1 == 2\n")
        passed, output = DockerSandbox().run_tests(ws)
    if not passed:
        print(f"[3/3] A test inside the container FAILED:\n{output}")
        return 1
    print("[3/3] Ran a test inside the container: passed. The sandbox works.")
    return 0


def cli():
    # Models can write any character. Show "?" instead of crashing if the window cannot print one.
    sys.stdout.reconfigure(errors="replace")
    try:
        sys.exit(main())
    except SandboxError as e:
        sys.exit(f"Sandbox problem: {e}")


if __name__ == "__main__":
    cli()
