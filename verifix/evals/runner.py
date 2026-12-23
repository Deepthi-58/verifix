"""The eval runner: every task, several times, saved as it goes.

An "attempt" is one task with one seed. For each attempt the runner:
    1. runs the agent and writes a full trace,
    2. grades the result with the hidden tests,
    3. saves the result to disk straight away.
Because of step 3, an eval that is stopped (Ctrl+C, sleep, a crash) continues
where it left off with --resume.

    results/<run id>/config.json      settings of this eval
    results/<run id>/attempts.jsonl   one line per finished attempt
    results/<run id>/traces/          one trace per attempt
    results/<run id>/summary.md       the results table
    results/<run id>/results.csv      one row per attempt, for Excel or pandas
    results/traces.db                 all evals together, for SQL queries
"""

import json
import re
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime
from pathlib import Path

from verifix.agent.loop import run_agent
from verifix.evals.grader import grade_hidden
from verifix.evals.tasks import Task
from verifix.tracing import store
from verifix.tracing.trace import JsonlTracer

RESULTS_DIR = Path(__file__).resolve().parent.parent.parent / "results"
MAX_ERRORS_IN_A_ROW = 3


class EvalStopped(Exception):
    """The eval ended early. What was finished is saved."""


def new_run_id(model: str, name: str | None = None) -> str:
    """For example 2026-12-22_1530_qwen2.5-coder-7b. No colons: Windows forbids them."""
    label = re.sub(r"[^A-Za-z0-9._-]+", "-", name or model.partition(":")[2] or model).strip("-.")
    return f"{datetime.now():%Y-%m-%d_%H%M%S}_{label}"


def trace_path(run_dir: Path, task_id: str, seed: int) -> Path:
    return run_dir / "traces" / f"{task_id}__seed{seed}.jsonl"


def load_config(run_dir: Path) -> dict:
    return json.loads((run_dir / "config.json").read_text(encoding="utf-8"))


def load_attempts(run_dir: Path) -> list[dict]:
    """All saved attempts. If an attempt was repeated after an error, the last one counts."""
    path = run_dir / "attempts.jsonl"
    latest = {}
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        try:
            a = json.loads(line)
        except json.JSONDecodeError:
            continue  # half-written line after a crash: that attempt simply runs again
        latest[(a["task_id"], a["seed"])] = a
    return list(latest.values())


def all_runs(results_dir: Path = RESULTS_DIR) -> list[Path]:
    """Every eval folder, oldest first."""
    return sorted((p.parent for p in results_dir.glob("*/config.json")),
                  key=lambda d: load_config(d)["started"])


def create_run(results_dir: Path, run_id: str, tasks: list[Task], *, model: str, seeds: int,
               temperature: float, sandbox: str, max_steps: int, price_in: float = 0.0,
               price_out: float = 0.0) -> Path:
    run_dir = results_dir / run_id
    run_dir.mkdir(parents=True)  # fails if it exists: never write over an old eval
    config = {"run_id": run_id, "model": model, "temperature": temperature, "seeds": seeds,
              "sandbox": sandbox, "max_steps": max_steps, "price_in": price_in, "price_out": price_out,
              "started": datetime.now().isoformat(timespec="seconds"), "tasks": [t.id for t in tasks]}
    (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    store.save_run(results_dir / "traces.db", run_id, config)
    return run_dir


def pending(config: dict, attempts: list[dict]) -> list[tuple[str, int]]:
    """Attempts still to do. All tasks with seed 1 first, then all with seed 2, and so on,
    so a half-finished eval has already covered every task."""
    done = {(a["task_id"], a["seed"]) for a in attempts if a["stop_reason"] != "error"}
    return [(task_id, seed) for seed in range(1, config["seeds"] + 1) for task_id in config["tasks"]
            if (task_id, seed) not in done]


def run_attempt(run_dir: Path, config: dict, task: Task, seed: int, make_model, sandbox) -> dict:
    """Run and grade one attempt. Returns the row that goes into attempts.jsonl."""
    model = make_model(config["model"], config["temperature"], seed)
    with JsonlTracer(trace_path(run_dir, task.id, seed)) as tracer:
        r = run_agent(task.dir, model, max_steps=config["max_steps"], verbose=False,
                      sandbox=sandbox, tracer=tracer, grade=grade_hidden)
    cost = (r.input_tokens * config["price_in"] + r.output_tokens * config["price_out"]) / 1_000_000
    return {"task_id": task.id, "seed": seed, "suite": task.suite, "difficulty": task.difficulty,
            "bug_type": task.bug_type, "visible_passed": r.passed, "hidden_passed": bool(r.hidden_passed),
            "fixed": r.passed and bool(r.hidden_passed), "stop_reason": r.stop_reason, "steps": r.steps,
            "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
            "max_prompt_tokens": r.max_prompt_tokens, "cost_usd": round(cost, 6), "seconds": r.seconds,
            "false_finishes": r.false_finishes, "tools": r.tool_counts, "error": r.error, "diff": r.diff}


def outcome(a: dict) -> str:
    if a["stop_reason"] == "error":
        return "ERROR"
    if a["fixed"]:
        return "FIXED"
    return "VISIBLE ONLY" if a["visible_passed"] else "FAIL"


def _duration(seconds: float) -> str:
    minutes = max(1, round(seconds / 60))
    return f"{minutes // 60} h {minutes % 60} min" if minutes >= 60 else f"{minutes} min"


def run_eval(run_dir: Path, tasks: list[Task], make_model, sandbox, workers: int = 1, say=print) -> None:
    """Run every attempt that is not done yet.

    make_model(spec, temperature, seed) builds a model client, so unit tests can pass a fake one.
    """
    config = load_config(run_dir)
    by_id = {t.id: t for t in tasks}
    todo = pending(config, load_attempts(run_dir))
    gone = sorted({task_id for task_id, _ in todo} - by_id.keys())
    if gone:
        raise SystemExit(f"These tasks of the eval no longer exist: {', '.join(gone)}")
    total = len(config["tasks"]) * config["seeds"]
    db = run_dir.parent / "traces.db"
    started, finished, errors_in_a_row = time.monotonic(), 0, 0

    def save(a: dict) -> None:
        nonlocal finished, errors_in_a_row
        with open(run_dir / "attempts.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
        store.save_attempt(db, run_dir.name, a, trace_path(run_dir, a["task_id"], a["seed"]))
        finished += 1
        left = (time.monotonic() - started) / finished * (len(todo) - finished)
        eta = f"   about {_duration(left)} left" if finished < len(todo) else ""
        say(f"[{total - len(todo) + finished}/{total}] {a['task_id']:<26} seed {a['seed']}  "
            f"{outcome(a):<12} {a['steps']:>2} steps {a['seconds']:>5.0f} s{eta}")
        errors_in_a_row = errors_in_a_row + 1 if a["stop_reason"] == "error" else 0
        if a["stop_reason"] == "error":
            say(f"      {a['error'][:300]}")
        if errors_in_a_row >= MAX_ERRORS_IN_A_ROW:
            raise EvalStopped(f"{errors_in_a_row} attempts in a row had an error, so the eval stopped "
                              "instead of wasting time. Check that Ollama and Docker are running.")

    def attempt(item: tuple[str, int]) -> dict:
        return run_attempt(run_dir, config, by_id[item[0]], item[1], make_model, sandbox)

    if workers == 1:
        for item in todo:
            save(attempt(item))
        return
    # Several at once. Threads are enough: they mostly wait for the model and for Docker.
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        queue = iter(todo)
        running = {pool.submit(attempt, item) for _, item in zip(range(workers), queue)}
        while running:
            done, running = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                save(future.result())
                item = next(queue, None)
                if item is not None:
                    running.add(pool.submit(attempt, item))
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
