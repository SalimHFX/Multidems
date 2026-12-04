"""Step 3 of the evaluation: soft precision, recall and F1, and democratic metrics averaged over thresholds.

Method
------
S: the proposal x statement score matrix of one summary (AlignScore-base "nli", larger of the two directions).
Soft precision = mean over statements of each statement's best score over the proposals (column maximum); soft recall =
mean over proposals of each proposal's best score over the statements (row maximum, r_p); F1 = harmonic mean.
A summary with no statements gets precision undefined (NaN), recall 0 and F1 0.
Democratic metrics of a proposal set (Votes.metrics), from the consultation's vote matrix (participants x proposals,
+1 = supports):
  - agreement (%): mean over participants and proposals in the set of support
  - represented (%): share of participants supporting at least one proposal in the set
  - gap (coverage gap): max over proposals not in the set with >= 1 supporter of the normalised Hamming distance
    between vote vectors to the nearest proposal in the set
Included set at threshold t: {p : r_p > t}. Each democratic metric is computed for t = 0.80, 0.81, ..., 0.99 and
averaged. If no proposal exceeds t: represented = 0, gap = 1, agreement left out of the mean.
"""

import numpy as np
import pandas as pd
from scipy.spatial.distance import pdist, squareform

GRID = np.arange(80, 100) / 100


class Votes:
    def __init__(self, path):
        v = pd.read_csv(path, index_col="user_id")
        self.M = v.eq(1).to_numpy(np.uint8)                     # participants x proposals, 1 = supports
        self.D = squareform(pdist(self.M.T, metric="hamming"))  # distance between proposals' vote vectors
        self.elig = self.M.sum(axis=0) >= 1                     # proposals with at least one supporter
        self.pos = {p: j for j, p in enumerate(v.columns)}

    def metrics(self, ids):
        if not ids:
            return {"agreement": np.nan, "represented": 0.0, "gap": 1.0}
        idx = np.array([self.pos[p] for p in ids])
        sup = self.M[:, idx]
        mask = np.zeros(self.M.shape[1], bool)
        mask[idx] = True
        rest = np.flatnonzero(self.elig & ~mask)
        gap = float(self.D[np.ix_(rest, idx)].min(axis=1).max()) if len(rest) else 0.0
        return {"agreement": 100 * sup.mean(), "represented": 100 * sup.any(axis=1).mean(), "gap": gap}


def evaluate(S, votes):
    """S: DataFrame, proposals (index) x statements. Returns the metrics of one summary."""
    if S.shape[1] == 0:  # no statements: nothing to match
        r = pd.Series(0.0, index=S.index)
        P, R, F, n = np.nan, 0.0, 0.0, 0
    else:
        r = S.max(axis=1)
        P, R, n = S.max(axis=0).mean(), r.mean(), S.shape[1]
        F = 2 * P * R / (P + R)
    curve = pd.DataFrame([{"t": t, **votes.metrics(list(r.index[r > t]))} for t in GRID])
    return {"n_statements": n, "precision": P, "recall": R, "f1": F,
            "agreement": curve.agreement.mean(), "represented": curve.represented.mean(), "gap": curve.gap.mean()}
