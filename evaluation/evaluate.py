"""Evaluate summaries of one consultation.

Steps:
  0. Only the first MAX_WORDS = 250 words of each summary are evaluated: words are counted with text.split() (runs of
     spaces, tabs and line breaks separate words) and the text is cut after the 250th word, keeping its line breaks.
     results.csv gives each summary's word count and whether it was cut.
     The LLM rates the coherence of the evaluated text, 1-5 (evaluation/checks.py; cached in <out>/coherence.json).
  1. Each summary sentence is rewritten as statements ("We should ..."), one for each demand it reports, by Qwen3-30B-A3B (pinned) through Ollama
     (evaluation/statements.py). Outputs are cached per sentence in <out>/statements.json. Sentences that report no
     demand give no statements and are left out; results.csv counts them.
     Each statement is then checked by the LLM (evaluation/checks.py; one call per statement; cached in
     <out>/empty.json). Empty statements ("We should reduce.", "We should change something.") are removed and not
     scored: they count neither for nor against the summary. results.csv counts them (n_statements_removed).
  2. Every statement is scored against every proposal (English text, <data>/proposals_en.csv) with AlignScore-base
     in both directions; the larger score is kept (evaluation/alignscore.py). Cached in <out>/scores.csv.
  3. Precision, recall, F1 and the democratic metrics averaged over thresholds 0.80-0.99 (evaluation/metrics.py),
     using the vote matrix <data>/participants_proposals_matrix.csv.
Output: <out>/results.csv, one row per summary.

Usage: python -m evaluation.evaluate --data data/eurhope --out results/eurhope SUMMARY.txt [SUMMARY.txt ...]
"""

import argparse
import json
import re
from pathlib import Path

import pandas as pd
from tqdm import tqdm

from evaluation.checks import coherence, is_empty
from evaluation.statements import ask, split_sentences, unload
from evaluation.metrics import Votes, evaluate

MAX_WORDS = 250


def truncate(text):
    """text up to the end of its MAX_WORDS-th word (words as in str.split()), whitespace kept."""
    words = list(re.finditer(r"\S+", text))
    return text[:words[MAX_WORDS - 1].end()] if len(words) > MAX_WORDS else text


def statements(summaries, out):
    """One row per statement: summary, statement id, text. The LLM is called only for sentences not yet cached."""
    cache = out / "statements.json"
    store = json.loads(cache.read_text()) if cache.exists() else {}
    sents = [(name, s) for name, text in summaries.items() for s in split_sentences(text)]
    new = list(dict.fromkeys(s for _, s in sents if s not in store))
    for s in tqdm(new, desc="LLM statements"):
        store[s] = json.loads(ask(s)).get("claims", [])  # no "claims" key: no statements
        cache.write_text(json.dumps(store, indent=1, ensure_ascii=False))
    rows, count, sent = [], {}, []
    for name, s in sents:
        items = [c.strip().rstrip(".") + "." for c in store[s] if c.strip()]
        sent.append({"summary": name, "sentence": s, "n_statements": len(items)})
        for c in items:
            count[name] = count.get(name, 0) + 1
            rows.append({"summary": name, "statement": f"s{count[name]}", "text": c})
    units = pd.DataFrame(rows, columns=["summary", "statement", "text"])
    judged = cached(out / "empty.json", list(units.text), is_empty, "LLM empty check")
    units["is_empty"] = units.text.map(judged).astype(bool)  # astype: an empty column would otherwise be float
    return units, pd.DataFrame(sent)


def cached(path, keys, fn, desc):
    """{key: fn(key)}, calling fn only for keys not yet in the JSON cache at path."""
    store = json.loads(path.read_text()) if path.exists() else {}
    new = [k for k in dict.fromkeys(keys) if k not in store]
    for i, k in enumerate(tqdm(new, desc=desc, total=len(new))):
        store[k] = fn(k)
        if i % 20 == 19 or i == len(new) - 1:
            path.write_text(json.dumps(store, indent=1, ensure_ascii=False))
    return {k: store[k] for k in keys}


def scores(units, proposals, out):
    """One row per statement x proposal, with AlignScore in both directions. Reuses the cache for known pairs."""
    path = out / "scores.csv"
    pairs = units.merge(proposals[["proposal_id", "content_en"]], how="cross")
    old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["text", "proposal_id", "p2h", "h2p"])
    old = old[["text", "proposal_id", "p2h", "h2p"]].drop_duplicates(["text", "proposal_id"])
    pairs = pairs.merge(old, on=["text", "proposal_id"], how="left")
    todo = pairs[pairs.p2h.isna()]
    if len(todo):
        import torch
        from evaluation.alignscore import make_scorer
        device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
        scorer, n = make_scorer(device), 2048
        for i in tqdm(range(0, len(todo), n), desc=f"AlignScore ({device})"):
            c = todo.iloc[i:i + n]
            pairs.loc[c.index, "p2h"] = scorer.score(c.content_en.tolist(), c.text.tolist())
            pairs.loc[c.index, "h2p"] = scorer.score(c.text.tolist(), c.content_en.tolist())
    pairs = pairs.drop(columns="content_en")
    pairs.to_csv(path, index=False)
    return pairs


def main():
    ap = argparse.ArgumentParser(description="Evaluate summaries of one consultation.")
    ap.add_argument("--data", required=True, help="consultation folder (proposals_en.csv, participants_proposals_matrix.csv)")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("summaries", nargs="+", help="summary text files (plain English text)")
    a = ap.parse_args()
    data, out = Path(a.data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summaries, n_words = {}, {}
    for f in map(Path, a.summaries):
        name = f.stem if f.stem not in summaries else str(f)
        text = f.read_text()
        n_words[name] = len(text.split())
        summaries[name] = truncate(text)
    coh = cached(out / "coherence.json", list(summaries.values()), coherence, "LLM coherence")
    units, sents = statements(summaries, out)
    unload()  # free the LLM's memory before AlignScore loads
    kept = units.loc[~units.is_empty, ["summary", "statement", "text"]]
    sc = scores(kept, pd.read_csv(data / "proposals_en.csv"), out)
    sc["score"] = sc[["p2h", "h2p"]].max(axis=1)
    votes = Votes(data / "participants_proposals_matrix.csv")
    rows = []
    for name in summaries:
        g, sg, u = sc[sc.summary == name], sents[sents.summary == name], units[units.summary == name]
        S = (g.pivot(index="proposal_id", columns="statement", values="score") if len(g)
             else pd.DataFrame(index=list(votes.pos)))
        rows.append({"summary": name, "n_words": n_words[name], "truncated": n_words[name] > MAX_WORDS,
                     "coherence": coh[summaries[name]],
                     "n_sentences": len(sg), "n_sentences_without_statements": int((sg.n_statements == 0).sum()),
                     "n_statements_removed": int(u.is_empty.sum()), **evaluate(S, votes)})
    res = pd.DataFrame(rows)
    res.to_csv(out / "results.csv", index=False)
    pd.set_option("display.width", 200)
    print(res.round(3).to_string(index=False))
    print(f"\nResults: {out / 'results.csv'}")


if __name__ == "__main__":
    main()
