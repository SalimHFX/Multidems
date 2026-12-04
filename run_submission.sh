#!/usr/bin/env bash
# Run a submission end to end, as the organisers will: set it up, summarise every consultation in data/, and
# evaluate each summary.
#
#   ./run_submission.sh [SUBMISSION_DIR]     (default: submission)
#
# Summaries: outputs/<consultation>/summary.txt. Results: results/<consultation>/results.csv.
set -euo pipefail
cd "$(dirname "$0")"
SUB="${1:-submission}"

echo "== Setting up $SUB"
bash "$SUB/setup.sh"

for d in data/*/; do
  name="$(basename "$d")"
  out="outputs/$name/summary.txt"
  echo "== Summarising $name"
  mkdir -p "outputs/$name"
  bash "$SUB/summarise.sh" "$d" "$out"
  [ -s "$out" ] || { echo "no summary written to $out" >&2; exit 1; }
  echo "== Evaluating $name"
  ./evaluate.sh "$d" "$out"
done
