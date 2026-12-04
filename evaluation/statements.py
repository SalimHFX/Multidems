"""Step 1 of the evaluation: split a summary into sentences and rewrite each sentence as statements, one for each
demand it reports.

Method
------
Sentences: split on whitespace after . ! ? and on newlines; list bullets and numbering are stripped; empty strings
dropped (split_sentences).
Statements: each sentence is sent on its own to a local Ollama model (Qwen3-30B-A3B, Q4_K_M, pinned in
qwen3.Modelfile; thinking off, temperature 0,
seed 0, JSON output) with PROMPT_STATEMENTS, which asks for each demand the sentence reports as a statement in the proposals'
own form ("We should <verb> ..."), without reporting frames or quantifiers, one statement per list item and per side of
a disagreement; sentences that report no demand (e.g. that only name themes or say that views differ) return no
statements and are left out of the evaluation.
"""

import json
import re
import urllib.request

MODEL = "multidems-qwen3-30b-a3b"  # pinned weights: see qwen3.Modelfile and setup.sh
OLLAMA = "http://localhost:11434/api"

PROMPT_STATEMENTS = """The sentence below comes from a summary of citizen proposals. Rewrite it as the list of demands it reports.
Rules:
- Each item is one demand, written as a complete sentence in the form "We should <verb> ...". There must always be a verb after "should". If the sentence names the demand as a noun, add the verb it implies (e.g. "calls for more parks and cycle lanes" -> "We should create more parks", "We should build more cycle lanes"; "a public housing agency" -> "We should create a public housing agency").
- Drop reporting frames such as "many proposals call for", "citizens want", "there are calls for", "some ask", "others favour", "some advocate", and drop quantifiers such as "some", "many", "several". The reporting verb is not part of the demand (e.g. "Some advocate a four-day week" -> "We should introduce a four-day week", not "We should advocate a four-day week").
- If the sentence reports opposing positions, write each position as its own demand (e.g. "Some want A and B, while others want C and D" -> "We should A", "We should B", "We should C", "We should D").
- Keep each demand's direction and stance exactly; do not add, drop or soften content.
- If the sentence states no demand, return an empty list ({"claims": []}). A sentence states no demand if it only says that views differ, describes how proposals were received, or names themes or topics without saying what should be done about them (e.g. "Proposals also emphasize housing and public health.", "Transport proposals address rail and road safety.", "Agriculture was a leading theme.").
Return only JSON: {"claims": ["...", "..."]}

Sentence: """


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    parts = [re.sub(r"^\s*(?:[-•*]+|\d+[.)])\s*", "", s).strip() for s in parts]
    return [s for s in parts if s]


def _post(endpoint, body, timeout=600):
    req = urllib.request.Request(f"{OLLAMA}/{endpoint}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def ask(sentence, prompt=PROMPT_STATEMENTS):
    """Raw JSON string returned by the model for one sentence."""
    body = {"model": MODEL, "think": False, "stream": False, "format": "json",
            "options": {"temperature": 0, "seed": 0},
            "messages": [{"role": "user", "content": prompt + sentence}]}
    return _post("chat", body)["message"]["content"]


def statements(sentence, prompt=PROMPT_STATEMENTS):
    return [c.strip() for c in json.loads(ask(sentence, prompt))["claims"] if c.strip()]


def unload():
    """Free the model's GPU memory before AlignScore loads."""
    _post("generate", {"model": MODEL, "keep_alive": 0}, timeout=120)
