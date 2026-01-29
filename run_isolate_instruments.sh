#!/bin/bash
# Launcher for isolate_instruments.py: ensure Python, then run.
# The script auto-creates .venv and runs 'pip install -r requirements-isolate.txt' when deps are missing.
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if ! command -v python3 &>/dev/null; then
    echo "Python 3 not found."
    if [[ "$(uname)" == "Darwin" ]] && command -v brew &>/dev/null; then
        echo "Installing Python 3 via Homebrew ..."
        brew install python3
    else
        echo "Install Python 3 from https://www.python.org/downloads/ or run: brew install python3"
        exit 1
    fi
fi

# Use .venv if the script created one
if [[ -x "$SCRIPT_DIR/.venv/bin/python" ]]; then
    exec "$SCRIPT_DIR/.venv/bin/python" isolate_instruments.py "$@"
else
    exec python3 isolate_instruments.py "$@"
fi
