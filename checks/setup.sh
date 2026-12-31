#!/bin/sh
# Prepares a fresh copy: makes .venv with Python 3.11 or newer and installs the package with its dev tools.
set -e
cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/python ]; then
    for python in python3 python3.14 python3.13 python3.12 python3.11; do
        if "$python" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
            "$python" -m venv .venv
            break
        fi
    done
fi
[ -x .venv/bin/python ] || { echo "Python 3.11 or newer is needed" >&2; exit 1; }
.venv/bin/python -m pip install --quiet --editable '.[dev]'
