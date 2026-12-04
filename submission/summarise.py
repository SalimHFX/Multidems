"""Example summariser (a simple baseline, to show the interface): lists the ten most supported proposals.

Replace this with your own system. It reads the consultation in DATA_DIR and writes plain English text to
OUTPUT_FILE; see summarise.sh.
"""

import csv
import sys
from pathlib import Path


def main(data_dir, output_file):
    data_dir = Path(data_dir)
    with open(data_dir / "proposals_en.csv", newline="", encoding="utf-8") as f:
        text = {r["proposal_id"]: r["content_en"].strip() for r in csv.DictReader(f)}
    with open(data_dir / "participants_proposals_matrix.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    ids, votes = rows[0][1:], [r[1:] for r in rows[1:]]
    support = {p: sum(v[j] == "1" for v in votes) / len(votes) for j, p in enumerate(ids)}
    top = sorted(ids, key=support.get, reverse=True)[:10]
    lines = [f"{round(100 * support[p])}% of participants support this proposal: {text[p]}" for p in top]
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    Path(output_file).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:3])
