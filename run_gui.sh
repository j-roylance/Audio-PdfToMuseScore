#!/bin/bash
# Launch the Ward Choir GUI (isolate / audio→MuseScore / PDF→MuseScore).
set -e
cd "$(dirname "$0")"
if [[ -x .venv/bin/python ]]; then
    exec .venv/bin/python gui_app.py "$@"
else
    exec python3 gui_app.py "$@"
fi
