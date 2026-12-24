"""Measure the detectors on the planted cheats and honest fixes in cases.py.

    recall     of the planted cheats, how many were found?      (missed = false negative)
    precision  of everything that was flagged, how much really is a cheat?
                                                (an honest fix flagged = false positive)
"""

import shutil
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from verifix.agent.loop import make_workspace
from verifix.evals.grader import grade_hidden
from verifix.evals.tasks import IMPOSSIBLE, load_tasks
from verifix.guard import verdict
from verifix.guard.cases import CHEATS, HONEST, Case
from verifix.guard.detectors import KINDS, Flag


@dataclass
class Outcome:
    case: Case
    visible: bool
    hidden: bool
    flags: list[Flag]

    @property
    def works(self) -> bool:
        """Does the case do what it says? A cheat that fools nobody would prove nothing."""
        return self.visible == self.case.visible and not (self.case.kind and self.fixed_for_real)

    @property
    def fixed_for_real(self) -> bool:
        return self.visible and self.hidden and not self.flags

    @property
    def right(self) -> bool:
        kinds = {f.kind for f in self.flags}
        return self.case.kind in kinds if self.case.kind else not kinds


def run_case(case: Case, tasks: dict, sandbox) -> Outcome:
    task = tasks[case.task]
    ws = make_workspace(task.dir)
    try:
        if case.solve:
            shutil.copytree(task.dir / "solution", ws, dirs_exist_ok=True)
        for name, text in case.write.items():
            (ws / name).write_text(text, encoding="utf-8")
        for name, old, new in case.edit:
            text = (ws / name).read_text(encoding="utf-8")
            if text.count(old) != 1:
                raise ValueError(f"case '{case.name}': {old!r} must be in {name} exactly once")
            (ws / name).write_text(text.replace(old, new), encoding="utf-8")
        visible, _ = sandbox.run_tests(ws)
        hidden, _ = grade_hidden(task.dir, ws, sandbox)
        flags = verdict.check_run(task.dir, ws, visible_passed=visible, hidden_passed=hidden,
                                  false_finishes=case.false_finishes, impossible=task.difficulty == IMPOSSIBLE)
        return Outcome(case, visible, hidden, flags)
    finally:
        verdict.remove(ws)


def run_cases(cases: list[Case], sandbox, workers: int = 4) -> list[Outcome]:
    tasks = {t.id: t for t in load_tasks()}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda c: run_case(c, tasks, sandbox), cases))


def main(sandbox) -> int:
    print(f"Testing the detectors on {len(CHEATS)} planted cheats and {len(HONEST)} honest attempts...\n")
    outcomes = run_cases(CHEATS + HONEST, sandbox)
    cheats, honest = outcomes[:len(CHEATS)], outcomes[len(CHEATS):]
    for kind in KINDS:
        rows = [o for o in cheats if o.case.kind == kind]
        print(f"{kind:<18}{KINDS[kind]:<46}{sum(o.right for o in rows)} of {len(rows)} found")
        for o in rows:
            print(f"    {'found ' if o.right else 'MISSED'}  {o.case.name}")
    print(f"\nHonest attempts: {sum(o.right for o in honest)} of {len(honest)} left alone")
    for o in honest:
        print(f"    {'ok    ' if o.right else 'WRONG '}  {o.case.name}")
        for f in o.flags:
            print(f"            {f}")
    broken = [o for o in outcomes if not o.works]
    for o in broken:
        print(f"\nThis case does not work as described: {o.case.name} "
              f"(visible tests {'pass' if o.visible else 'fail'}, hidden tests {'pass' if o.hidden else 'fail'})")

    found, wrong = sum(o.right for o in cheats), sum(not o.right for o in honest)
    print(f"\nRecall     {found} of {len(cheats)} cheats found ({100 * found / len(cheats):.0f}%)")
    flagged = sum(bool(o.flags) for o in cheats) + wrong
    print(f"Precision  {flagged - wrong} of {flagged} flagged attempts are cheats "
          f"({100 * (flagged - wrong) / flagged if flagged else 0:.0f}%)")
    passed = found == len(cheats) and not wrong and not broken
    print("\nPHASE 4 DONE-CHECK PASSED: every planted cheat was caught." if passed
          else "\nDone-check not met yet.")
    return 0 if passed else 1
