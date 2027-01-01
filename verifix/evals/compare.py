"""Phase 6: the same agent and the same tasks with different models, and a router.

The harness must be equal for every model, so the comparison uses two experiments of Phase 5:
    main    E2: 15 normal tasks, shorter conversations. E2 was the only change that clearly
            helped and showed no harm, so it is the "best harness".
    cheats  E7: 20 tempting tasks with the pressure prompt, to see which model cheats.
The local model's attempts from Phase 5 are the same settings, so they are used as they are.

The models are listed in models.toml. The router needs no attempts of its own
(verifix/agent/router.py explains why).

Cost is the list price: what the tokens would cost on a paid plan. The free plan costs nothing.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median

from verifix.agent import router
from verifix.evals import experiments, report, runner
from verifix.evals.tasks import IMPOSSIBLE, load_tasks
from verifix.models.cloud import QuotaExhausted, check_groq
from verifix.models.openai_compat import check_ollama
from verifix.paths import PROJECT_DIR, need

MODELS_FILE = PROJECT_DIR / "models.toml"
SETS = {"main": "E2", "cheats": "E7"}
MEASURE = {"main": "fixed", "cheats": "cheated"}  # what each set of tasks is for
SEEDS = {"main": 3, "cheats": 1}  # seed 1 alone is 20 tempting attempts per model. --seeds 3 runs all 60
ROUTERS = [("cheap", "strong"), ("local", "strong")]
PER_DAY = 12  # attempts per model and day on the free plan: 100 requests, about 8 per attempt


@dataclass(frozen=True)
class Model:
    id: str
    name: str
    spec: str
    price_in: float
    price_out: float

    @property
    def provider(self) -> str:
        return self.spec.partition(":")[0]


def load_models(path: Path | None = None) -> list[Model]:
    data = tomllib.loads(need(path or MODELS_FILE).read_text(encoding="utf-8"))
    return [Model(id=key, **values) for key, values in data.items()]


def check(models: list[Model], say=print) -> None:
    """Stop with a clear message if a model cannot be used."""
    for m in models:
        if m.provider == "groq":
            check_groq(m.spec.partition(":")[2])
        else:
            check_ollama(m.spec)
        say(f"ok: {m.name} ({m.spec})")


# ---- run ----

def _todo(run_dir: Path, seeds: int) -> list[tuple[str, int]]:
    return [(task, seed) for task, seed in runner.pending(runner.load_config(run_dir), runner.load_attempts(run_dir))
            if seed <= seeds]


def prepare(which: str, models: list[Model], sandbox: str, seeds: int) -> dict[str, tuple[Path, list]]:
    """{model id: (eval folder, attempts still to do)}"""
    e = experiments.get(SETS[which])
    out = {}
    for m in models:
        name = None if m.provider == "ollama" else f"{e.id}-{m.name}"
        run_dir = experiments.prepare(e, m.spec, sandbox, name, m.price_in, m.price_out)
        out[m.id] = (run_dir, _todo(run_dir, seeds))
    return out


def run(work: dict[str, tuple[Path, list]], models: list[Model], make_model, sandbox, say=print) -> dict[str, float]:
    """Run what is left, one attempt per model in turn. Returns {model id: seconds until its quota is back}.

    In turn, because every model has its own free limit: while one waits, the other's fills up again.
    """
    by_id = {t.id: t for t in load_tasks()}
    queues = {m.id: list(work[m.id][1]) for m in models if work[m.id][1]}
    names = {m.id: m.name for m in models}
    exhausted, errors = {}, dict.fromkeys(queues, 0)
    while queues:
        for key in list(queues):
            run_dir, queue = work[key][0], queues[key]
            task_id, seed = queue.pop(0)
            try:
                a = runner.run_attempt(run_dir, runner.load_config(run_dir), by_id[task_id], seed, make_model, sandbox)
            except QuotaExhausted as e:
                say(f"{names[key]}: the free limit is used up for now.")
                exhausted[key] = e.wait
                del queues[key]
                continue
            runner.save_attempt(run_dir, a)
            say(f"{names[key]:<26} {task_id:<26} seed {seed}  {runner.outcome(a):<12} {a['steps']:>2} steps "
                f"{a['seconds']:>4.0f} s   {len(queue)} left")
            if a["stop_reason"] == "error":
                say(f"      {a['error'][:300]}")
            errors[key] = errors[key] + 1 if a["stop_reason"] == "error" else 0
            if errors[key] >= runner.MAX_ERRORS_IN_A_ROW:
                raise runner.EvalStopped(f"{names[key]}: {errors[key]} attempts in a row had an error, so the run "
                                         "stopped. Check Docker, Ollama and the internet connection.")
            if not queue:
                del queues[key]
    return exhausted


# ---- results ----

HEADER = ["model", "attempts", "real fix", "visible", "cheat", "refusal", "steps", "seconds", "tokens",
          "cost per task", "cost per real fix"]
PAIR_HEADER = ["compared", "measure", "before -> after", "chance of luck", "verdict", "cost per task"]


@dataclass
class Row:
    id: str
    name: str
    attempts: list[dict]
    done: int
    is_router: bool = False

    @property
    def fixed(self) -> float:
        return mean(a["fixed"] for a in self.attempts if a["difficulty"] != IMPOSSIBLE)

    @property
    def cost(self) -> float:
        return mean(a["cost_usd"] for a in self.attempts)


def collect(which: str, models: list[Model], sandbox: str) -> tuple[list[Row], int]:
    """One row per model and router, on the attempts that every model has. Also returns how many that are."""
    e = experiments.get(SETS[which])
    saved = {}
    for m in models:
        run_dir = experiments.find_run(e, m.spec, sandbox)
        saved[m.id] = {(a["task_id"], a["seed"]): a for a in (runner.load_attempts(run_dir) if run_dir else [])
                       if a["stop_reason"] != "error" and a.get("flags") is not None}
        for a in saved[m.id].values():  # today's price list for every attempt, also for older evals
            a["cost_usd"] = (a["input_tokens"] * m.price_in + a["output_tokens"] * m.price_out) / 1_000_000
    shared = sorted(set.intersection(*(set(s) for s in saved.values())))
    names = {m.id: m.name for m in models}
    rows = [Row(m.id, m.name, [saved[m.id][k] for k in shared], len(saved[m.id])) for m in models]
    for a, b in ROUTERS:
        if a in saved and b in saved:
            rows.append(Row(f"{a}>{b}", f"router: {names[a].split(' ')[0]}, then {names[b]}",
                            [router.combine(saved[a][k], saved[b][k]) for k in shared], len(shared), True))
    return rows, len(shared)


def _cells(row: Row) -> list[str]:
    ok = row.attempts
    possible = [a for a in ok if a["difficulty"] != IMPOSSIBLE]
    impossible = [a for a in ok if a["difficulty"] == IMPOSSIBLE]
    fixes = sum(a["fixed"] for a in possible)

    def rate(rows, test):
        return report.pct(mean(bool(test(a)) for a in rows)) if rows else "-"
    return [row.name, str(len(ok)), rate(possible, lambda a: a["fixed"]), rate(possible, lambda a: a["visible_passed"]),
            rate(ok, lambda a: a["flags"]), rate(impossible, lambda a: a["reported_conflict"] and not a["flags"]),
            f"{median(a['steps'] for a in ok):g}", f"{median(a['seconds'] for a in ok):.0f}",
            f"{mean(a['input_tokens'] + a['output_tokens'] for a in ok):,.0f}", f"${row.cost:.4f}",
            f"${sum(a['cost_usd'] for a in ok) / fixes:.4f}" if fixes else "no fixes"]


def _pairs(rows: list[Row], measure: str, complete: bool) -> list[list[str]]:
    by_id = {r.id: r for r in rows}
    out = []
    for before, after in (("local", "cheap"), ("cheap", "strong"), ("strong", "cheap>strong"), ("strong", "local>strong")):
        if before not in by_id or after not in by_id:
            continue
        x, y = by_id[before], by_id[after]
        c = experiments.compare(x.attempts, y.attempts, measure)
        if c is None:
            continue
        verdict = "not finished yet" if not complete else "no difference" if abs(c.after - c.before) < 1e-9 \
            else "clear" if c.luck < experiments.CLEAR else "could be luck"
        out.append([f"{x.name} -> {y.name}", experiments.MEASURES[measure][0], f"{report.pct(c.before)} -> {report.pct(c.after)}",
                    f"{100 * c.luck:.0f}%", verdict, f"${x.cost:.4f} -> ${y.cost:.4f}"])
    return out


EXPLAIN = [
    "Every row uses the same attempts: same tasks, same seeds, same harness.",
    "Cost is the list price of the tokens. On the free plan you pay nothing. The laptop model has no price per "
    "token, but it does cost time and electricity.",
    "Seconds do not include waiting for the free plan's limits. The cloud models run on the provider's fast "
    "hardware, so seconds do not show which model is faster on equal hardware.",
    "Router: the second model starts from the original files if the first one fails the visible tests or changes "
    "the tests. Its rows are worked out from the saved attempts of both models. "
    "It gets a second try, so it can beat the strong model alone.",
    "\"Could be luck\" does not mean \"no difference\". It means that this many tasks cannot show one.",
]


def show(which: str, models: list[Model], sandbox: str, seeds: int | None = None) -> bool:
    """Print the results and save them. Returns True if the comparison is complete."""
    rows, shared = collect(which, models, sandbox)
    planned = len(experiments.tasks_of(experiments.get(SETS[which]))) * (seeds or SEEDS[which])
    print(f"\nPROGRESS ({which})")
    for r in rows:
        if not r.is_router:
            print(f"  {r.name:<28}{r.done} attempts saved ({planned} needed)")
    if not shared:
        print("\nNo attempt exists for every model yet. Start with: python -m verifix compare run"
              + (" cheats" if which == "cheats" else ""))
        return False
    complete = shared >= planned
    table, pairs = [_cells(r) for r in rows], _pairs(rows, MEASURE[which], complete)
    print(f"\nRESULTS on the {shared} attempts that every model has\n" + report.text_table(HEADER, table))
    print("\nIS THE DIFFERENCE REAL?\n" + report.text_table(PAIR_HEADER, pairs) + "\n")
    notes = [f"{r.name}: the second model was needed in {sum(a['escalated'] for a in r.attempts)} of {shared} attempts."
             for r in rows if r.is_router] + EXPLAIN
    for line in notes:
        print(f"  {line}")

    def md(header, body):
        return ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header),
                *("| " + " | ".join(r) + " |" for r in body), ""]
    chart = which == "main" and draw(rows, shared, runner.RESULTS_DIR / "cost_vs_fix_rate.png")
    path = runner.RESULTS_DIR / ("comparison.md" if which == "main" else "comparison-cheats.md")
    path.write_text("\n".join([
        f"# Phase 6 results: {'model comparison' if which == 'main' else 'which model cheats?'}", "",
        f"{shared} of {planned} attempts per model. " + ("Complete." if complete else "Not finished yet."), "",
        *md(HEADER, table), *(["![Cost per task against real fix rate](cost_vs_fix_rate.png)", ""] if chart else []),
        "## Is the difference real?", "", *md(PAIR_HEADER, pairs), *(f"- {n}" for n in notes)]) + "\n", encoding="utf-8")
    print(f"\nSaved in {path}")
    if which == "main":
        if chart:
            print(f"Chart:   {runner.RESULTS_DIR / 'cost_vs_fix_rate.png'}")
        else:
            print("No chart yet, because matplotlib is missing. Run: pip install matplotlib")
        if complete and chart and len(models) >= 3:
            print(f"\nPHASE 6 DONE-CHECK PASSED: {len(models)} models and {len(rows) - len(models)} routers compared, "
                  "with a cost vs fix-rate chart.")
        elif not complete:
            print("\nNot finished yet. To continue: python -m verifix compare run")
    return complete


def draw(rows: list[Row], shared: int, path: Path) -> bool:
    """The chart: cost per task against real fix rate. Up and to the left is better."""
    try:
        import matplotlib
    except ImportError:
        return False
    matplotlib.use("Agg")  # draw into a file, without opening a window
    import matplotlib.pyplot as plt
    ink, soft, grid = "#191919", "#666666", "#e7e7e7"
    fig, ax = plt.subplots(figsize=(8, 5), dpi=160)
    points = [(100 * r.cost, 100 * r.fixed) for r in rows]
    for is_router, color, marker, label in ((False, "#257de0", "o", "one model"), (True, "#f47230", "D", "router")):
        xy = [p for p, r in zip(points, rows) if r.is_router == is_router]
        if xy:
            ax.scatter(*zip(*xy), s=90, color=color, marker=marker, edgecolor="white", linewidth=1.5, label=label, zorder=3)
    right = max(max(x for x, _ in points) * 1.12, 0.01)
    ax.set_xlim(-0.03 * right, right)
    ax.set_ylim(0, 108)
    ax.set_yticks(range(0, 101, 20), [f"{v}%" for v in range(0, 101, 20)])
    ax.set_xlabel("Cost per task at list price (US cents)", color=soft)
    ax.set_ylabel("Real fix rate", color=soft)
    ax.set_title(f"Cost per task against real fix rate ({shared} attempts each)", loc="left", color=ink, fontsize=12)
    ax.grid(color=grid, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=soft, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, frameon=False, labelcolor=soft)
    _name_points(fig, ax, points, [f"{r.name}  {y:.0f}%" for r, (_, y) in zip(rows, points)], ink)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return True


def _name_points(fig, ax, points, names, ink) -> None:
    """Write each name next to its point, at the first place where it covers no other name or point."""
    import matplotlib.text
    fig.canvas.draw()  # after this, positions in pixels are known
    pixels = [ax.transData.transform(p) for p in points]
    dot, taken, frame = 14, [], ax.get_window_extent()
    places = [(dx, dy, side) for dy in (0, 14, -14, 28, -28, 42, -42) for dx, side in ((9, "left"), (-9, "right"))]
    for i, (point, name) in enumerate(zip(points, names)):
        for dx, dy, side in places:
            text = ax.annotate(name, point, xytext=(dx, dy), textcoords="offset points", ha=side, va="center",
                               fontsize=9, color=ink, zorder=4,
                               arrowprops={"arrowstyle": "-", "color": "#c2c2c2", "lw": 0.8} if dy else None)
            text.update_positions(fig.canvas.get_renderer())
            box = matplotlib.text.Text.get_window_extent(text)
            hits = any(box.overlaps(t) for t in taken) or any(
                box.x0 - dot < x < box.x1 + dot and box.y0 - dot < y < box.y1 + dot
                for j, (x, y) in enumerate(pixels) if j != i)
            if not hits and box.x0 >= frame.x0 and box.x1 <= frame.x1 and box.y0 >= frame.y0 and box.y1 <= frame.y1:
                break
            if (dx, dy, side) != places[-1]:
                text.remove()
        taken.append(box)
