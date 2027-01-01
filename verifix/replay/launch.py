"""Start the replay app in the browser."""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

NO_STREAMLIT = ('The replay app needs Streamlit. Install it once with:  pip install "streamlit>=1.50"\n'
                "Then run the same command again.")


def command(port: int) -> list[str]:
    """Only this computer can open the page: the traces are nobody else's business."""
    app = Path(__file__).resolve().parent / "app.py"
    return [sys.executable, "-m", "streamlit", "run", str(app), "--server.address", "localhost",
            "--server.port", str(port), "--server.showEmailPrompt", "false",
            "--browser.gatherUsageStats", "false", "--client.toolbarMode", "minimal"]


def launch(results_dir: Path, demo: bool = False, port: int = 8501) -> int:
    if importlib.util.find_spec("streamlit") is None:
        raise SystemExit(NO_STREAMLIT)
    print(f"The replay app opens in your browser: http://localhost:{port}\nTo stop it, press Ctrl+C here.")
    env = {**os.environ, "VERIFIX_RESULTS": str(results_dir), "VERIFIX_DEMO": "1" if demo else "0"}
    try:
        return subprocess.run(command(port), env=env, check=False).returncode
    except KeyboardInterrupt:
        return 0
