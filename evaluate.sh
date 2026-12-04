#!/usr/bin/env bash
# Evaluate one or more summaries of one consultation.
#
#   ./evaluate.sh DATA_DIR SUMMARY.txt [SUMMARY.txt ...]
#
# e.g. ./evaluate.sh data/eurhope outputs/eurhope/summary.txt
# Results: results/<consultation>/results.csv (one row per summary). Needs ./setup.sh and a running Ollama server
# (Ollama is only called for summary sentences not seen before). Set VENV=path if the environment is not ./.venv.
set -euo pipefail
cd "$(dirname "$0")"
[ $# -ge 2 ] || { sed -n '2,8p' "$0"; exit 1; }

VENV="${VENV:-.venv}"
[ -x "$VENV/bin/python" ] || { echo "no environment at $VENV: run ./setup.sh first" >&2; exit 1; }
DATA="${1%/}"; shift
"$VENV/bin/python" -m evaluation.evaluate --data "$DATA" --out "results/$(basename "$DATA")" "$@"
