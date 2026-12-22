#!/bin/sh
# Double-click in Finder to play. Installs pygame if it is missing.
cd "$(dirname "$0")" || exit 1
if ! .venv/bin/python -c "import pygame" >/dev/null 2>&1; then
    python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt || exit 1
fi
exec .venv/bin/python main.py
