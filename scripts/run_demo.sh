#!/usr/bin/env bash
# Copyright (c) 2026 Reishin. All rights reserved.
set -euo pipefail

if [[ $# -gt 1 ]]; then
    printf 'Usage: %s [new-journal-path]\n' "$0" >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."
demo_python=.venv/bin/python
if [[ ! -x "$demo_python" ]]; then
    python3 -m venv .venv
fi

journal_args=()
if [[ $# -eq 1 ]]; then
    journal_args=(--journal "$1")
fi

"$demo_python" -m pip install -e '.[research]'
"$demo_python" -B -m edgelab.capstone "${journal_args[@]}" demo
exec "$demo_python" -B -m edgelab.dashboard --demo
