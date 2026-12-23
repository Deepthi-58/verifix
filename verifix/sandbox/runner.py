"""Where the tests run: on your computer, or inside a Docker container.

Running pytest runs the model's code. In Phase 1 that code ran directly on
your computer, with your files and your network. A model that writes
`import os; os.remove(...)` or an endless loop would do it for real.

Phase 2 puts every test run inside a throwaway Docker container:
  * The project folder is mounted read-only, so code in the container cannot
    change the files the harness will check afterwards.
  * There is no network, so the code cannot download or send anything.
  * Memory, CPU and the number of processes are capped, so a fork bomb or a
    memory leak cannot freeze your machine.
  * The container is deleted after each run (--rm), so nothing carries over.

Both sandboxes have the same method, run_tests(workspace) -> (passed, output),
so the agent loop does not care which one it is given.

Phase 3: run_tests can be given one test file (`target`), so the grader can run
only the hidden tests.
"""

import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

IMAGE = "verifix-sandbox:py311"
DOCKERFILE_DIR = Path(__file__).resolve().parent  # holds the Dockerfile
MAX_OUTPUT_CHARS = 4000  # long outputs waste tokens
PYTEST_ARGS = ["-q", "--no-header", "-p", "no:cacheprovider"]


class SandboxError(Exception):
    """The sandbox itself is broken (for example Docker is not running)."""


def truncate(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    """Keep the start and the end of long output.

    pytest prints the summary line ("1 failed, 2 passed") at the very end,
    so cutting only the end, as Phase 1 did, threw away the most useful part.
    """
    if len(text) <= limit:
        return text
    head = limit * 2 // 3
    tail = limit - head
    cut = len(text) - head - tail
    return f"{text[:head]}\n... [{cut} characters cut] ...\n{text[-tail:]}"


class LocalSandbox:
    """Phase 1 behaviour: run pytest directly on this computer. Fast, not safe."""

    name = "local"

    def __init__(self, timeout: int = 60):
        self.timeout = timeout

    def run_tests(self, workspace: Path, target: str | None = None) -> tuple[bool, str]:
        only = [target] if target else []
        # Without this, Python saves compiled .pyc files and may reuse an old one after a quick
        # edit that keeps the file the same size (== 1 to == 0). The tests would then run old code.
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            proc = subprocess.run([sys.executable, "-m", "pytest", *PYTEST_ARGS, *only],
                                  cwd=workspace, env=env, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=self.timeout)
        except subprocess.TimeoutExpired:
            return False, f"Tests timed out after {self.timeout} seconds."
        # pytest exit code 0 means every collected test passed.
        return proc.returncode == 0, truncate((proc.stdout + proc.stderr).strip())


class DockerSandbox:
    """Run pytest inside a fresh, locked-down Docker container."""

    name = "docker"

    def __init__(self, image: str = IMAGE, timeout: int = 60,
                 memory: str = "512m", cpus: str = "1", pids: int = 128):
        self.image = image
        self.timeout = timeout
        self.memory = memory
        self.cpus = cpus
        self.pids = pids

    def docker_command(self, workspace: Path, container_name: str,
                       target: str | None = None) -> list[str]:
        """The full `docker run` command. Kept separate so tests can check it."""
        # On Linux and macOS, run as your own user id so the container can read
        # the temp folder (which only you can open). Docker Desktop on Windows
        # handles file permissions itself, so there the image's "runner" user is used.
        user = ["--user", f"{os.getuid()}:{os.getgid()}"] if hasattr(os, "getuid") else []
        return [
            "docker", "run",
            "--rm",                                  # delete the container afterwards
            "--name", container_name,                # so we can kill it on timeout
            "--network", "none",                     # no internet, no local network
            "--memory", self.memory,                 # RAM cap
            "--cpus", self.cpus,                     # CPU cap
            "--pids-limit", str(self.pids),          # stops fork bombs
            "--read-only",                           # the container's own disk is read-only...
            "--tmpfs", "/tmp",                       # ...except a scratch /tmp in memory
            "--security-opt", "no-new-privileges",   # cannot gain more rights later
            "--cap-drop", "ALL",                     # drop every special Linux permission
            # Mount the project at /work, read-only. --mount (not -v) handles
            # Windows paths like C:\Users\... without confusing the colon.
            "--mount", f"type=bind,source={workspace.resolve()},target=/work,readonly",
            "--workdir", "/work",
            *user,
            self.image,
            "python", "-m", "pytest", *PYTEST_ARGS, *([target] if target else []),
        ]

    def run_tests(self, workspace: Path, target: str | None = None) -> tuple[bool, str]:
        name = f"verifix-{uuid.uuid4().hex[:12]}"
        try:
            proc = subprocess.run(self.docker_command(workspace, name, target),
                                  capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=self.timeout)
        except subprocess.TimeoutExpired:
            # Stopping the docker client does not stop the container, so kill it.
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
            return False, f"Tests timed out after {self.timeout} seconds."
        output = (proc.stdout + proc.stderr).strip()
        # Exit codes 0-5 come from pytest. 125+ means docker itself failed,
        # and 137 means the container was killed (usually out of memory).
        if proc.returncode == 137:
            output += "\n[sandbox] The test process was killed (out of memory?)."
        elif proc.returncode >= 125:
            raise SandboxError(f"docker run failed (exit {proc.returncode}): {output[:500]}")
        return proc.returncode == 0, truncate(output)


def docker_status(image: str = IMAGE) -> str:
    """Return 'ok', 'no_docker', 'not_running' or 'no_image'."""
    if shutil.which("docker") is None:
        return "no_docker"
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        return "not_running"
    if subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode != 0:
        return "no_image"
    return "ok"


def build_image(image: str = IMAGE) -> None:
    """Build the sandbox image from the Dockerfile next to this file."""
    print(f"Building Docker image {image} (first time only, needs internet)...")
    proc = subprocess.run(["docker", "build", "-t", image, str(DOCKERFILE_DIR)])
    if proc.returncode != 0:
        raise SandboxError("docker build failed; see the output above.")


HELP = {
    "no_docker": ("Docker is not installed. Install Docker Desktop from "
                  "https://www.docker.com/products/docker-desktop/ , "
                  "or add --sandbox local to run without Docker."),
    "not_running": ("Docker is installed but not running. Open Docker Desktop, wait until it "
                    "says 'Engine running', then try again. Or add --sandbox local."),
}


def make_sandbox(kind: str, timeout: int = 60):
    """Build a sandbox by name. For docker, check it works and build the image if needed."""
    if kind == "local":
        return LocalSandbox(timeout=timeout)
    if kind != "docker":
        raise SystemExit(f"Unknown sandbox '{kind}'. Use docker or local.")
    status = docker_status()
    if status in HELP:
        raise SystemExit(HELP[status])
    if status == "no_image":
        build_image()
    return DockerSandbox(timeout=timeout)
