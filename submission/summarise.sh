#!/usr/bin/env bash
# TEMPLATE: write one summary of one consultation.
#
#   submission/summarise.sh DATA_DIR OUTPUT_FILE
#
# DATA_DIR holds one consultation:
#   proposals_en.csv                  proposal_id, content_en (English translation), content_original, language
#   participants_proposals_matrix.csv user_id, then one column per proposal_id; +1 = supports, -1 = does not
# OUTPUT_FILE: write the summary there as plain English text (UTF-8). No proposal ids, markup or citations: the
# evaluation reads the text itself. Only the first 250 words (text.split()) are evaluated.
#
# Replace the line below with a call to your own summariser. Keep the two arguments.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DATA_DIR="$1"
OUTPUT_FILE="$2"

python3 "$HERE/summarise.py" "$DATA_DIR" "$OUTPUT_FILE"
