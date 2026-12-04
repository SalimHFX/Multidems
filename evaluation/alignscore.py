"""AlignScore-base scorer (yzha/AlignScore checkpoint, "nli" mode), padded to the longest pair in each batch.

The AlignScore package pads every pair to 512 tokens; proposals and statements are ~30-60 tokens, so this module pads
each batch to its longest pair instead (truncation unchanged) and sorts pairs by length before batching. With right
padding and an attention mask the scores are unchanged (largest difference from the package 2e-6 in our checks).
"""

import numpy as np
from alignscore import AlignScore
from alignscore.inference import Inferencer
from huggingface_hub import hf_hub_download


def _batch_tokenize(self, premise, hypo):
    assert isinstance(premise, list) and isinstance(hypo, list) and len(premise) == len(hypo)
    batch = []
    for p, h in zip(self.chunks(premise, self.batch_size), self.chunks(hypo, self.batch_size)):
        try:
            b = self.tokenizer(p, h, truncation="only_first", padding="longest",
                               max_length=self.tokenizer.model_max_length, return_tensors="pt")
        except Exception:
            b = self.tokenizer(p, h, truncation=True, padding="longest",
                               max_length=self.tokenizer.model_max_length, return_tensors="pt")
        batch.append(b)
    return batch


class FastScorer:
    def __init__(self, device="cpu", batch_size=64, mode="nli"):
        Inferencer.batch_tokenize = _batch_tokenize
        self.s = AlignScore(model="roberta-base", batch_size=batch_size, device=device,
                            ckpt_path=hf_hub_download("yzha/AlignScore", "AlignScore-base.ckpt"),
                            evaluation_mode=mode, verbose=False)

    def score(self, contexts, claims):
        order = np.argsort([len(a) + len(b) for a, b in zip(contexts, claims)], kind="stable")
        out = self.s.score(contexts=[contexts[i] for i in order], claims=[claims[i] for i in order])
        res = np.empty(len(order))
        res[order] = out
        return res.tolist()


def make_scorer(device="cpu", batch_size=64):
    return FastScorer(device, batch_size)
