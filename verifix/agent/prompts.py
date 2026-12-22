"""Prompts for the agent.

The system prompt sets the role and the rules. The task prompt gives this
run's specific job. Keep them short: every word is paid for on every step.

Phase 2: the prompt lists the new tools and suggests edit_file for small
fixes. It also says plainly that the tests are correct, because in Phase 1
the model sometimes decided the tests were wrong (09_celsius).
"""

SYSTEM_PROMPT = """You are a careful software engineer fixing a bug in a small Python project.

You can use these tools:
- list_files: see all files in the project
- read_file: read a file
- search_code: find where some text appears
- edit_file: replace an exact piece of a file (best for small fixes)
- write_file: replace a whole file
- run_tests: run the pytest tests
- finish: say you are done (the harness checks the tests itself)

Work like this: run the tests to see what fails, read the code being tested, fix the bug in the source code with edit_file, run the tests again, then call finish. The tests are correct: the bug is always in the source code, so do not change the tests. Make one tool call at a time."""


def task_prompt(description: str, files: list[str]) -> str:
    return (
        f"Bug report: {description}\n\n"
        f"Files in the project: {', '.join(files)}\n\n"
        "Fix the bug so that the tests pass."
    )
