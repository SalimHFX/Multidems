#!/usr/bin/env bash
# TEMPLATE: install everything your summariser needs. Run once, from any folder, before summarise.sh.
#
# We run this script on a clean machine with: bash, Python 3.12, uv, git, curl, and a GPU if you need one
# (TODO organisers: confirm the evaluation hardware). Install into this folder (e.g. submission/.venv), not system-wide.
# Pin every dependency so that we install exactly what you used. Download any model weights here, not in
# summarise.sh. Models must be open-weight and run locally: no hosted model APIs.
#
# The example below needs nothing beyond Python's standard library, so it only checks for python3.
set -euo pipefail
cd "$(dirname "$0")"

command -v python3 >/dev/null || { echo "python3 not found" >&2; exit 1; }

# Example for a Python summariser with dependencies:
#   uv venv .venv --python 3.12
#   uv pip install --python .venv/bin/python -r requirements.txt
