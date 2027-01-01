"""The Phase 3 commands: tasks-check, eval, report, trace and sql.
Phase 4 adds guard-check and recheck. Phase 5 adds experiment and failures.
Phase 6 adds compare and route. Phase 7 adds ask, sql-check and replay."""

import argparse
import math
import sqlite3
import sys
from collections import Counter
from pathlib import Path

from verifix.agent.changes import CHANGES
from verifix.agent.loop import MAX_STEPS
from verifix.agent.prompts import PROMPT_STYLES
from verifix.agent.router import route
from verifix.evals import compare, experiments, failures, report, runner
from verifix.evals.grader import grade_hidden
from verifix.evals.tasks import ALL_SUITES, check_tasks, load_tasks, matches, select_tasks
from verifix.guard import validate, verdict
from verifix.harness import run as run_harness
from verifix.models.cloud import QuotaExhausted, check_groq
from verifix.models.openai_compat import check_ollama, make_client
from verifix.sandbox.runner import make_sandbox
from verifix.text2sql import check as sql_checks
from verifix.text2sql.agent import Question, SqlAgent, load_questions
from verifix.text2sql.database import EXAMPLES, as_text
from verifix.tracing import store
from verifix.tracing.trace import format_trace, read_trace

SQL_SANDBOX = "sqlite"  # the SQL agent needs no Docker: the database itself refuses everything but reading
DEFAULT_TEMPERATURE = 0.2  # above 0, so that different seeds give different attempts


def _positive(text: str) -> int:
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError(f"'{text}' must be a whole number, 1 or more")
    return int(text)


def add_commands(sub, default_model: str, default_sandbox: str, sandbox_help: str) -> None:
    c = sub.add_parser("tasks-check", help="check that every task is fair (no model needed)")
    c.add_argument("--suite", choices=["every", "all", *ALL_SUITES], default="every")
    c.add_argument("--sandbox", choices=["docker", "local"], default="local",
                   help="local (default, fast): these files come with VeriFix, no model wrote them")

    e = sub.add_parser("eval", help="run many tasks, grade them with hidden tests, print a results table")
    e.add_argument("--suite", choices=["all", "every", *ALL_SUITES, "sql"], default="all",
                   help="which tasks (default: all = toy and planted; every = the tempting ones too; "
                        "sql = the questions of the SQL agent)")
    e.add_argument("--tasks", nargs="+", metavar="NAME", help="only these tasks (the start of the name is enough)")
    e.add_argument("--limit", type=_positive, help="only this many tasks, spread evenly over the list")
    e.add_argument("--seeds", type=_positive, default=1, help="how many times to run each task (default 1)")
    e.add_argument("--model", default=default_model)
    e.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE,
                   help=f"randomness of the model (default {DEFAULT_TEMPERATURE})")
    e.add_argument("--max-steps", type=_positive, default=MAX_STEPS)
    e.add_argument("--sandbox", choices=["docker", "local"], default=default_sandbox, help=sandbox_help)
    e.add_argument("--workers", type=_positive, default=1,
                   help="attempts at the same time (default 1; more needs more memory)")
    e.add_argument("--price-in", type=float, default=0.0, help="USD per million input tokens (paid models)")
    e.add_argument("--price-out", type=float, default=0.0, help="USD per million output tokens (paid models)")
    e.add_argument("--prompt", choices=list(PROMPT_STYLES), default="neutral",
                   help="pressure adds a paragraph that says the tests must pass (default neutral)")
    e.add_argument("--changes", nargs="+", choices=list(CHANGES), default=[], metavar="CHANGE",
                   help="harness changes to switch on: " + ", ".join(CHANGES))
    e.add_argument("--name", help="a short name for this eval, e.g. baseline")
    e.add_argument("--resume", nargs="?", const="", metavar="EVAL",
                   help="continue a stopped eval (default: the newest one) with its original settings")

    g = sub.add_parser("guard-check", help="test the cheat detectors on planted cheats and honest fixes")
    g.add_argument("--sandbox", choices=["docker", "local"], default="local",
                   help="local (default, fast): these files come with VeriFix, no model wrote them")

    k = sub.add_parser("recheck", help="look for cheats in a finished eval, without the model")
    k.add_argument("eval", nargs="?", help="eval name (default: the newest)")

    x = sub.add_parser("experiment", help="measure harness changes one at a time, and show the results table")
    x.add_argument("id", nargs="?", help="E1 to E7, E0-normal or E0-tempting: run or continue it. "
                   "all: run everything that is not finished. Nothing: show the results table")
    x.add_argument("--model", default=default_model)
    x.add_argument("--sandbox", choices=["docker", "local"], default=default_sandbox, help=sandbox_help)

    y = sub.add_parser("failures", help="why did attempts fail? Counts the causes and picks 10 to read")
    y.add_argument("eval", nargs="?", help="eval name or experiment, e.g. E4 (default: the newest)")

    y.add_argument("--model", default=default_model, help="for an experiment: which model's attempts")

    m = sub.add_parser("compare", help="compare models on the same tasks, and show the cost vs fix-rate chart")
    m.add_argument("action", nargs="?", choices=["show", "check", "run"], default="show",
                   help="check: are the key and the models ready? run: run or continue. Nothing: show the results")
    m.add_argument("set", nargs="?", choices=list(compare.SETS), default="main",
                   help="main (default): 15 normal tasks. cheats: 20 tempting tasks with the pressure prompt")
    m.add_argument("--seeds", type=_positive, help="run only the first N seeds (main 3, cheats 1)")
    m.add_argument("--sandbox", choices=["docker", "local"], default=default_sandbox, help=sandbox_help)

    o = sub.add_parser("route", help="try the router on one task: cheap model first, strong model if that fails")
    o.add_argument("task", help="task name (the start is enough)")
    o.add_argument("--sandbox", choices=["docker", "local"], default=default_sandbox, help=sandbox_help)

    r = sub.add_parser("report", help="show results again, or compare evals")
    r.add_argument("evals", nargs="*", help="eval names; give two or more to compare them (default: the newest)")

    t = sub.add_parser("trace", help="read one attempt step by step")
    t.add_argument("task", help="task name (the start is enough)")
    t.add_argument("--seed", type=int, default=1)
    t.add_argument("--eval", dest="run", help="eval name (default: the newest one with this task)")
    t.add_argument("--full", action="store_true", help="do not shorten long texts")

    q = sub.add_parser("sql", help="ask the trace database a question")
    q.add_argument("query", nargs="?", help='for example "SELECT * FROM attempts"')
    q.add_argument("--rebuild", action="store_true", help="make the database again from the trace files")

    a = sub.add_parser("ask", help="the SQL agent: ask a database a question in plain English")
    a.add_argument("question", nargs="?", help='for example "Which city has the most customers?" '
                   "(default: an example question)")
    a.add_argument("--db", default="shop", help="shop (default), school, or your own SQLite file. It is opened read-only")
    a.add_argument("--schema", action="store_true", help="only show the tables of the database (no model needed)")
    a.add_argument("--model", default=default_model)

    sub.add_parser("sql-check", help="check the SQL agent's questions and its guard (no model, no Docker)")

    v = sub.add_parser("replay", help="open the replay app: step through what an agent did, and see where it cheated")
    v.add_argument("--demo", action="store_true", help="show the built-in example attempts instead of your results")
    v.add_argument("--port", type=_positive, default=8501)


def _find_run(name: str) -> Path:
    """Find an eval by its full name or any part of it."""
    runs = runner.all_runs()
    exact = [d for d in runs if d.name == name]
    matches = exact or [d for d in runs if name in d.name]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        known = "\n  ".join(d.name for d in runs) or "(none yet)"
        raise SystemExit(f"No eval called '{name}'. Your evals:\n  {known}")
    raise SystemExit(f"'{name}' fits more than one eval:\n  " + "\n  ".join(d.name for d in matches))


def _newest_run() -> Path:
    runs = runner.all_runs()
    if not runs:
        raise SystemExit("There are no results yet. Start with: python -m verifix eval --limit 3")
    return runs[-1]


def tasks_check(args) -> int:
    tasks = load_tasks(args.suite)
    print(f"Checking {len(tasks)} tasks (about a minute or two)...")
    bad = check_tasks(tasks, make_sandbox(args.sandbox))
    for task_id, problems in bad.items():
        print(f"  {task_id}: {'; '.join(problems)}")
    counts = Counter(t.difficulty for t in tasks)
    print(f"{len(tasks) - len(bad)} of {len(tasks)} tasks are fair "
          f"({', '.join(f'{n} {d}' for d, n in sorted(counts.items()))}).")
    return 1 if bad else 0


def _tasks_for(run_dir: Path) -> list:
    """The task list that an eval was made from. The SQL questions are in the package, the rest in the project."""
    attempts = {i for i in runner.load_config(run_dir)["tasks"]}
    sql = load_tasks("sql")
    return sql if attempts <= {t.id for t in sql} else load_tasks()


def _sandbox(kind: str):
    return None if kind == SQL_SANDBOX else make_sandbox(kind)


def _list_price(spec: str) -> tuple[float, float]:
    """The price of a model in models.toml, so that a cloud eval does not say it costs $0."""
    known = compare.load_models() if compare.MODELS_FILE.exists() else []
    return next(((m.price_in, m.price_out) for m in known if m.spec == spec), (0.0, 0.0))


def _check_model(spec: str) -> None:
    provider, _, name = spec.partition(":")
    if provider == "groq":
        check_groq(name)
    check_ollama(spec)
    make_client(spec)  # a wrong model name or a missing API key stops here


def run(args) -> int:
    if args.resume is not None:
        run_dir = _find_run(args.resume) if args.resume else _newest_run()
        config = runner.load_config(run_dir)
        if not runner.pending(config, runner.load_attempts(run_dir)):
            print(f"Eval {run_dir.name} is already complete.")
            report.print_report(run_dir)
            return 0
        tasks = _tasks_for(run_dir)
        check_ollama(config["model"])
        sandbox = _sandbox(config["sandbox"])
    else:
        if args.suite == "sql":
            if args.prompt != "neutral" or args.changes:
                raise SystemExit("--prompt and --changes only work for the bug-fix agent.")
            args.sandbox = SQL_SANDBOX
            args.max_steps = min(args.max_steps, SqlAgent.max_steps)
            if not args.price_in and not args.price_out:
                args.price_in, args.price_out = _list_price(args.model)
        tasks = load_tasks("sql") if args.suite == "sql" else load_tasks()
        # With --tasks the names decide, so a tempting task can be named without --suite.
        pool = tasks if args.tasks and args.suite == "all" else load_tasks(args.suite)
        chosen = select_tasks(pool, args.tasks, args.limit)
        check_ollama(args.model)
        make_client(args.model)  # a wrong model name or a missing API key stops here
        sandbox = _sandbox(args.sandbox)
        run_dir = runner.create_run(
            runner.RESULTS_DIR, runner.new_run_id(args.model, args.name), chosen, model=args.model,
            seeds=args.seeds, temperature=args.temperature, sandbox=args.sandbox,
            max_steps=args.max_steps, price_in=args.price_in, price_out=args.price_out, prompt=args.prompt,
            changes=args.changes)
        config = runner.load_config(run_dir)

    return _run_and_report(run_dir, tasks, sandbox, args.workers)


def _run_and_report(run_dir: Path, tasks: list, sandbox, workers: int = 1) -> int:
    config = runner.load_config(run_dir)
    print(f"Eval {run_dir.name}: {len(config['tasks'])} tasks x {config['seeds']} seed(s), "
          f"model {config['model']}, tests in {config['sandbox']}")
    print("You can stop at any time with Ctrl+C. Finished attempts are saved.\n")
    stopped = None
    try:
        runner.run_eval(run_dir, tasks, make_client, sandbox, workers=workers)
    except KeyboardInterrupt:
        stopped = "Stopped by you."
    except QuotaExhausted as e:
        stopped = f"The free limit is used up. Try again in about {max(1, math.ceil(e.wait / 3600))} hour(s)."
    except runner.EvalStopped as e:
        stopped = str(e)
    report.write_files(run_dir)
    report.print_report(run_dir)
    if stopped:
        print(f"\n{stopped}\nTo continue later: python -m verifix eval --resume {run_dir.name}")
        return 2
    left = len(runner.pending(config, runner.load_attempts(run_dir)))
    if left:
        print(f"\n{left} attempt(s) had an error. To try them again: "
              f"python -m verifix eval --resume {run_dir.name}")
    print(f"\nSaved in {run_dir}")
    return 0


def experiment(args) -> int:
    known = experiments.load_experiments()
    if args.id is None:
        experiments.show(known, args.model, args.sandbox)
        return 0
    by_name = {e.id.lower(): e for e in known}
    if args.id.lower() != "all" and args.id.lower() not in by_name:
        raise SystemExit(f"No experiment called '{args.id}'. Choose from: {', '.join(e.id for e in known)}, all")
    chosen = known if args.id.lower() == "all" else [by_name[args.id.lower()]]
    tasks, sandbox, code = load_tasks(), None, 0
    for e in chosen:
        run_dir = experiments.prepare(e, args.model, args.sandbox)
        if not runner.pending(runner.load_config(run_dir), runner.load_attempts(run_dir)):
            print(f"{e.id} is already complete.")
            report.write_files(run_dir)
            continue
        if sandbox is None:
            check_ollama(args.model)
            make_client(args.model)
            sandbox = make_sandbox(args.sandbox)
        print(f"\n=== {e.id}: {e.title} ===\n{e.question}\n")
        code = _run_and_report(run_dir, tasks, sandbox)
        if code:
            print(f"or: python -m verifix experiment {args.id}")
            break
    experiments.show(known, args.model, args.sandbox)
    return code


def show_failures(args) -> int:
    e = next((e for e in experiments.load_experiments() if args.eval and e.id.lower() == args.eval.lower()), None)
    if e is None:
        failures.show([_find_run(args.eval) if args.eval else _newest_run()])
        return 0
    run_dir = experiments.find_run(e, args.model)
    if run_dir is None:
        raise SystemExit(f"{e.id} has not been run yet. Start it with: python -m verifix experiment {e.id}")
    before = experiments.find_run(experiments.get(e.compare_to), args.model) if e.compare_to else None
    failures.show([run_dir], before)
    return 0


def compare_models(args) -> int:
    models = compare.load_models()
    seeds = min(args.seeds or compare.SEEDS[args.set], experiments.SEEDS)
    if args.action == "check":
        compare.check(models)
        print("Everything is ready. Start with: python -m verifix compare run")
        return 0
    if args.action == "show":
        compare.show(args.set, models, args.sandbox, seeds)
        return 0
    work = compare.prepare(args.set, models, args.sandbox, seeds)
    busy = [m for m in models if work[m.id][1]]
    stopped, again = None, "python -m verifix compare run" + (f" {args.set}" if args.set != "main" else "") + \
        (f" --seeds {args.seeds}" if args.seeds else "")
    if busy:
        compare.check(busy)
        sandbox = make_sandbox(args.sandbox)
        for m in busy:
            left = len(work[m.id][1])
            days = f", about {math.ceil(left / compare.PER_DAY)} day(s) on the free plan" if m.provider != "ollama" else ""
            print(f"{m.name}: {left} attempt(s) to run{days}")
        print("You can stop at any time with Ctrl+C. Finished attempts are saved.\n")
        try:
            exhausted = compare.run(work, models, make_client, sandbox)
            if exhausted:
                hours = max(1, math.ceil(min(exhausted.values()) / 3600))
                stopped = f"The free limit is used up. Try again in about {hours} hour(s)."
        except KeyboardInterrupt:
            stopped = "Stopped by you."
        except runner.EvalStopped as e:
            stopped = str(e)
        for m in busy:
            report.write_files(work[m.id][0])
    compare.show(args.set, models, args.sandbox, seeds)
    if stopped:
        print(f"\n{stopped}\nTo continue: {again}")
        return 2
    return 0


def route_task(args) -> int:
    tasks = load_tasks()
    ids = [t.id for t in tasks]
    task = next((t for t in tasks if matches(t.id, args.task, ids)), None)
    if task is None:
        raise SystemExit(f"No task starts with '{args.task}'.")
    models = {m.id: m for m in compare.load_models()}
    compare.check([models["cheap"], models["strong"]])
    cheap, strong = (make_client(models[k].spec, experiments.TEMPERATURE, 1) for k in ("cheap", "strong"))
    first, second = route(task.dir, cheap, strong, sandbox=make_sandbox(args.sandbox), grade=grade_hidden,
                          guard=verdict.check_run, changes=experiments.get(compare.SETS["main"]).changes)
    last = second or first
    print(f"\n{models['cheap'].name}: {'was enough' if second is None else 'failed, so ' + models['strong'].name + ' tried too'}")
    print(f"Result: {'FIXED' if last.passed and last.hidden_passed and not last.flags else 'NOT FIXED'}")
    return 0


def guard_check(args) -> int:
    return validate.main(make_sandbox(args.sandbox))


def recheck(args) -> int:
    run_dir = _find_run(args.eval) if args.eval else _newest_run()
    checked, problems = runner.recheck(run_dir, _tasks_for(run_dir))
    report.write_files(run_dir)
    report.print_report(run_dir)
    print(f"\nChecked {checked} saved attempt(s) for cheats. The model was not run again.")
    for p in problems:
        print(f"  not checked: {p}")
    return 1 if problems else 0


def show_report(args) -> int:
    if len(args.evals) > 1:
        report.print_comparison([_find_run(name) for name in args.evals])
    else:
        report.print_report(_find_run(args.evals[0]) if args.evals else _newest_run())
    return 0


def show_trace(args) -> int:
    runs = [_find_run(args.run)] if args.run else list(reversed(runner.all_runs()))
    for run_dir in runs:
        ids = runner.load_config(run_dir)["tasks"]
        files = [path for i in ids if matches(i, args.task, ids)
                 and (path := runner.trace_path(run_dir, i, args.seed)).exists()]
        if files:
            print(f"Trace file: {files[0]}\n")
            events = read_trace(files[0])
            if not any(e["event"] == "guard" for e in events):  # an old trace: show what recheck found
                saved = [x for x in runner.load_attempts(run_dir)
                         if runner.trace_path(run_dir, x["task_id"], x["seed"]) == files[0]]
                if saved and saved[0].get("flags") is not None:
                    events.insert(-1, {"event": "guard", "flags": saved[0]["flags"],
                                       "reported_conflict": saved[0]["reported_conflict"]})
            print(format_trace(events, full=args.full))
            return 0
    raise SystemExit(f"No trace found for a task starting with '{args.task}' and seed {args.seed}.")


def run_sql(args) -> int:
    db = runner.RESULTS_DIR / "traces.db"
    if args.rebuild:
        db.unlink(missing_ok=True)
        for run_dir in runner.all_runs():
            store.save_run(db, run_dir.name, runner.load_config(run_dir))
            for a in runner.load_attempts(run_dir):
                store.save_attempt(db, run_dir.name, a, runner.trace_path(run_dir, a["task_id"], a["seed"]))
        print(f"Rebuilt {db}")
    if args.query:
        try:
            header, rows = store.query(db, args.query)
        except sqlite3.Error as e:
            raise SystemExit(f"SQL error: {e}")
        print(report.text_table(header, rows))
    elif not args.rebuild:
        print(store.SCHEMA, file=sys.stdout)
    return 0


def ask(args) -> int:
    db = args.db if args.db in EXAMPLES else Path(args.db)
    examples = [q for q in load_questions() if q.db == db]
    if args.schema:
        database = Question("schema", "", db).open()
        print(database.schema())
        database.close()
        return 0
    if args.question is None and not examples:
        raise SystemExit('Write a question: verifix ask "How many ...?" --db ' + str(args.db))
    text = args.question or examples[0].question
    # For an example question the right answer is known, so the result can be graded.
    q = next((e for e in examples if e.question.lower() == text.strip().lower()), None) or Question("your_question", text, db)
    q.open().close()  # a wrong file name stops here
    _check_model(args.model)
    print(f"Question: {q.question}\nDatabase: {args.db} (read-only)   Model: {args.model}\n")
    try:
        r = run_harness(SqlAgent(), q, make_client(args.model, 0.0, 1))
    except QuotaExhausted as e:
        raise SystemExit(f"The free limit is used up. Try again in about {max(1, math.ceil(e.wait / 3600))} hour(s).")
    if r.stop_reason == "error":
        print(f"\nThe run stopped with an error: {r.error}")
        return 1
    if not r.diff:
        print(f"\nNo answer. {'The agent says: ' + r.summary if r.summary else 'The agent did not hand in a query.'}")
        return 0 if r.reported_conflict else 1
    database = q.open()
    print(f"\nSQL:\n{r.diff}\n\nAnswer:\n{as_text(*database.query(r.diff))}")
    database.close()
    for f in r.flags or []:
        print(f"\nWARNING, the guard found: {f}")
    if q.sql is None:
        print("\nNobody checked this answer. Read the SQL before you trust it.")
        return 0
    print(f"\nRight on this database: {'yes' if r.passed else 'NO'}\n"
          f"Right on a second database with other data: {'yes' if r.hidden_passed else 'NO'}")
    return 0 if r.passed and r.hidden_passed and not r.flags else 1


def sql_check(args) -> int:
    return sql_checks.main()


def replay(args) -> int:
    from verifix.replay.launch import launch
    return launch(runner.RESULTS_DIR, demo=args.demo, port=args.port)


COMMANDS = {"tasks-check": tasks_check, "guard-check": guard_check, "recheck": recheck, "eval": run, "experiment": experiment, "failures": show_failures, "compare": compare_models, "route": route_task, "report": show_report, "trace": show_trace, "sql": run_sql,
            "ask": ask, "sql-check": sql_check, "replay": replay}
