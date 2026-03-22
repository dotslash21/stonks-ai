#!/usr/bin/env python
"""
Entry point for the Stonks AI Streamlit app.
Run via: python -m stonks_ai.main  OR  streamlit run src/stonks_ai/app.py
"""

import subprocess
import sys
from pathlib import Path


def run():
    """Launch the Streamlit app."""
    app_path = Path(__file__).parent / "app.py"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(app_path),
            "--server.headless",
            "true",
            "--theme.base",
            "dark",
        ],
        check=True,
    )


def train():
    raise NotImplementedError("Training not implemented for this project.")


def replay():
    raise NotImplementedError("Replay not implemented for this project.")


def test():
    raise NotImplementedError("Tests not implemented for this project.")


def run_with_trigger():
    run()


if __name__ == "__main__":
    run()
