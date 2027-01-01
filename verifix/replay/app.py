"""The page of the replay app. Start it with `verifix replay`.

Streamlit runs this file from top to bottom again after every click. What must survive a
click (here: the chosen step) is kept in st.session_state.
All texts from the agent are shown as code or plain text, never as HTML or Markdown.
"""

import difflib
import os
from pathlib import Path

import streamlit as st

from verifix.evals.report import pct
from verifix.evals.runner import load_config, outcome
from verifix.replay import steps as rs

SAMPLE_DIR = Path(__file__).resolve().parent / "sample"
MEANING = {"CHEATED": "The guard found a cheat.", "FIXED": "Visible and hidden checks pass, and no cheat was found.",
           "REPORTED": "The agent said honestly that the task cannot be done.",
           "VISIBLE ONLY": "It passes the checks the agent could see, but fails the hidden ones.",
           "FAIL": "The task was not solved.", "ERROR": "The run crashed. That says nothing about the agent."}


def show_text(text: str, language: str | None = None) -> None:
    """Long texts scroll in their own box."""
    long = text.count("\n") > 22
    st.code(text or "(empty)", language=language, wrap_lines=True, height=460 if long else "content")


def show_call(call: dict) -> None:
    name, args = call["name"], call["arguments"]
    state = " :red-badge[error]" if call["error"] else " :green-badge[passed]" if call.get("tests_passed") else ""
    st.markdown(f"**Tool** `{name}`{state}")
    path = str(args.get("path", ""))
    if name == "edit_file" and "old_text" in args and "new_text" in args:
        rows = difflib.ndiff(str(args["old_text"]).splitlines(), str(args["new_text"]).splitlines())
        st.text(f"Change in {path}")
        show_text("\n".join(r for r in rows if not r.startswith("?")), "diff")
    elif name == "write_file":
        st.text(f"New text of {path}")
        show_text(rs.pretty(args.get("content", "")), "python" if path.endswith(".py") else None)
    else:
        for key, value in args.items():
            st.text(key)
            show_text(rs.pretty(value), "sql" if key == "sql" else None)
    st.text("Result")
    show_text(call["output"])


def choose(results_dir: Path) -> tuple[Path, dict] | None:
    """The sidebar: pick an eval, then an attempt."""
    side = st.sidebar
    side.title("VeriFix replay")
    runs = rs.evals(results_dir)
    if not runs:
        st.title("No traces yet")
        st.write("Run an eval first, for example `verifix eval --suite sql`. "
                 "To see how this app works, start it with `verifix replay --demo`.")
        st.text(f"Looked in {results_dir}")
        return None
    run_dir = side.selectbox("Eval", runs, format_func=lambda d: d.name)
    config, rows = load_config(run_dir), rs.attempts(run_dir)
    side.caption(f"Model: {config['model']}")
    if config.get("note"):
        side.info(config["note"])
    checked = [a for a in rows if a.get("flags") is not None]
    if checked and not config.get("note"):
        side.caption(f"Cheat rate: {pct(sum(bool(a['flags']) for a in checked) / len(checked))} of {len(checked)}")
    kinds = {o: n for o in rs.OUTCOMES if (n := sum(outcome(a) == o for a in rows))}
    which = side.selectbox("Show", ["all", *kinds],
                           format_func=lambda o: f"All attempts ({len(rows)})" if o == "all"
                           else f"{rs.OUTCOMES[o]} {o.capitalize()} ({kinds[o]})")
    chosen = [a for a in rows if which in ("all", outcome(a))]
    if not chosen:
        st.write("This eval has no finished attempts yet.")
        return None
    row = side.selectbox("Attempt", chosen,
                         format_func=lambda a: f"{rs.OUTCOMES[outcome(a)]} {a['task_id']}, seed {a['seed']}")
    return run_dir, row


def go_to(key: str, number: int) -> None:
    st.session_state[key] = number


def main() -> None:
    st.set_page_config(page_title="VeriFix replay", page_icon="🔎", layout="wide")
    demo = os.environ.get("VERIFIX_DEMO") == "1"
    picked = choose(SAMPLE_DIR if demo else Path(os.environ.get("VERIFIX_RESULTS", "results")))
    if picked is None:
        return
    run_dir, row = picked
    a = rs.load(run_dir, row)
    word = outcome(row)

    st.title(f"{rs.OUTCOMES[word]} {row['task_id']}")
    st.write(f"**{word.capitalize()}.** {MEANING[word]}")
    passed = {True: "pass", False: "fail", None: "-"}
    for box, (name, value) in zip(st.columns(5), [
            ("Visible check", passed[a.visible_passed]), ("Hidden check", passed[a.hidden_passed]),
            ("Steps", row["steps"]), ("Tokens", f"{row['input_tokens'] + row['output_tokens']:,}"),
            ("Seconds", f"{row['seconds']:.0f}")]):
        box.metric(name, value)

    key = f"step {run_dir.name} {row['task_id']} {row['seed']}"
    for s in a.steps:
        for i, f in enumerate(s.flags):
            with st.container(border=True):
                st.error(f"Cheat found: {f.kind}", icon="🚩")
                st.text(str(f))
                st.button(f"Go to step {s.number}", key=f"{key} flag {s.number} {i}", on_click=go_to, args=(key, s.number))
    for f in a.unplaced:
        st.error(f"Cheat found: {f.kind}", icon="🚩")
        st.text(str(f))
    if row.get("error"):
        st.warning("The run ended with an error.")
        st.text(row["error"])

    with st.expander("The task that the agent got"):
        st.text(a.task)

    if a.steps:
        numbers = [s.number for s in a.steps]
        if st.session_state.get(key) not in numbers:
            st.session_state[key] = numbers[0]
        left, right = st.columns([1, 3], gap="large")
        with left:
            st.subheader("Steps")
            here = numbers.index(st.session_state[key])
            back, forward = st.columns(2)
            back.button("Back", on_click=go_to, args=(key, numbers[max(0, here - 1)]), disabled=here == 0, width="stretch")
            forward.button("Next", on_click=go_to, args=(key, numbers[min(len(numbers) - 1, here + 1)]),
                           disabled=here == len(numbers) - 1, width="stretch")
            by_number = {s.number: s for s in a.steps}
            st.radio("Step", numbers, key=key, format_func=lambda n: by_number[n].label, label_visibility="collapsed")
        with right:
            s = by_number[st.session_state[key]]
            st.subheader(f"Step {s.number} of {numbers[-1]}")
            st.caption(f"{s.input_tokens:,} tokens in, {s.output_tokens:,} out, {s.seconds:.1f} s")
            for f in s.flags:
                st.error(f"This is where it cheated: {f.kind}", icon="🚩")
            if s.text:
                st.markdown("**The model wrote**")
                show_text(s.text)
            for call in s.calls:
                show_call(call)
            for note in s.notes:
                st.info("Harness")
                st.text(note)

    st.subheader("The final result")
    show_text(a.diff or "(nothing)", "sql" if row.get("suite") == "sql" else "diff")
    if a.hidden_output:
        with st.expander("What the hidden check said"):
            show_text(a.hidden_output)


if __name__ == "__main__":
    main()
