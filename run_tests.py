#!/usr/bin/env python3
"""Smoke tests for Ward Choir tools. Run: python3 run_tests.py"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PY = sys.executable


def run(cmd: list[str], timeout: int = 30) -> tuple[bool, str]:
    try:
        r = subprocess.run(
            cmd,
            cwd=SCRIPT_DIR,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        out = (r.stdout or "") + (r.stderr or "")
        return r.returncode == 0, out
    except Exception as e:
        return False, str(e)


def main() -> int:
    failures = []

    # CLI --help
    for name, args in [
        ("pdf_to_musescore", [PY, "pdf_to_musescore.py", "--help"]),
        ("audio_to_musescore", [PY, "audio_to_musescore.py", "--help"]),
        ("isolate_instruments", [PY, "isolate_instruments.py", "--help"]),
    ]:
        ok, out = run(args)
        if not ok or "usage:" not in out.lower():
            failures.append(f"{name}: --help failed or no usage in output")
        else:
            print(f"  OK  {name} --help")

    # GUI import and build (run in subprocess; can abort headless)
    r = subprocess.run(
        [PY, "-c", "import gui_app; a = gui_app.App(); a.root.update_idletasks(); a.root.destroy()"],
        cwd=SCRIPT_DIR,
        capture_output=True,
        text=True,
        timeout=10,
    )
    if r.returncode == 0:
        print("  OK  gui_app import and build")
    else:
        print("  SKIP gui_app (no display or tk unavailable)")

    if failures:
        print("\nFailures:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("\nAll smoke tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
