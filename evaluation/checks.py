"""LLM checks used by the evaluation: the coherence of a summary (step 0) and empty statements (step 1).

Method
------
Both use the evaluation's pinned LLM (evaluation/statements.py: Qwen3-30B-A3B through Ollama; thinking off,
temperature 0, seed 0, JSON output).
Coherence: one call per summary (the text as evaluated, i.e. after the 250-word cut), with the summary only, rated 1-5
(higher better) on SummEval's definition of coherence (Fabbri et al., 2021, TACL 9, Sec. 4.3, quoting the DUC quality
question on structure and coherence).
Empty statements: one call per statement, with PROMPT_EMPTY. A statement is empty if it does not say what should be
done: it is only a verb ("We should reduce.") or its object carries no content ("We should change something.").
General but contentful statements ("We should cooperate.") are not empty. Empty statements are removed before
scoring: they count neither for nor against the summary.
"""

import json

from evaluation.statements import MODEL, _post

COHERENCE = ("Coherence - the collective quality of all sentences. We align this dimension with the DUC quality "
             "question of structure and coherence whereby \"the summary should be well-structured and "
             "well-organized. The summary should not just be a heap of related information, but should build "
             "from sentence to sentence to a coherent body of information about a topic.\"")

PROMPT_COHERENCE = """You will be given a summary. Rate the summary on one dimension, on a scale from 1 to 5 (higher better).

{definition}

Summary:
{summary}

Return only JSON: {{"score": <integer from 1 to 5>}}"""

PROMPT_EMPTY = """Below is a demand of the form "We should ...". Decide whether it is empty.
A demand is empty if it does not say what should be done: it is only a verb (e.g. "We should reduce.", "We should have.", "We should consider."), or the verb's object or complement carries no content (e.g. "We should reduce things.", "We should do it.", "We should increase more.", "We should change something.").
A demand is not empty if it says what should be done, even if it is general or short (e.g. "We should cooperate.", "We should cooperate more closely.", "We should support one another.", "We should make everything free.", "We should reduce emissions.").
Return only JSON: {"empty": true} or {"empty": false}

Demand: """


def _json(prompt):
    body = {"model": MODEL, "think": False, "stream": False, "format": "json",
            "options": {"temperature": 0, "seed": 0}, "messages": [{"role": "user", "content": prompt}]}
    return json.loads(_post("chat", body)["message"]["content"])


def coherence(summary):
    """Coherence of one summary, 1-5."""
    return int(_json(PROMPT_COHERENCE.format(definition=COHERENCE, summary=summary))["score"])


def is_empty(statement):
    """True if the statement does not say what should be done."""
    return bool(_json(PROMPT_EMPTY + statement)["empty"])
