"""Inspect matched-candidate evidence and high-recall errors in the aggregate."""

import numpy as np
from sklearn.metrics import roc_auc_score

from analysis.phase3.common import ROOT, SEED, TRAIN, VAL, read, require, save
from analysis.phase3.context_eval import get
from analysis.phase3.context_features import OUT, PRIVATE


def cohorts(worlds):
    labels = []
    values = {7: [], 29: []}
    counts = []
    for i in worlds:
        table = read(ROOT / "labels" / f"{i}.json")
        with np.load(PRIVATE / f"{i}.npz") as z:
            labels.extend([table[k] for k in z["keys"]])
            names = z["group_extra"].tolist()
            for days in values:
                values[days].extend(z[f"group{days}"])
            counts.extend(np.column_stack([z["account7"][:, 0] > 0, z["account29"][:, 0] > 0]))
    y = np.array(labels) == "positive"
    c = np.array(labels) == "control"
    valid = y | c
    stats = {}
    for days, rows in values.items():
        r = np.array(rows)
        stats[days] = {}
        for j, k in enumerate(names):
            a = r[:, j]
            stats[days][k] = dict(
                positive=a[y].mean(), control=a[c].mean(), auc=roc_auc_score(y[valid], a[valid])
            )
    return dict(coverage=np.mean(counts, axis=0), signals=stats)


def high():
    d, _, p = get(False)
    draws = np.random.default_rng(SEED).multinomial(12, np.full(12, 1 / 12), 1000)
    cost = {}
    for k in (
        "no_device",
        "recent",
        "profile_graph",
        "combined",
        "history",
        "continuity",
        "business",
    ):
        idx = np.argsort(-p[k], kind="stable")
        pos = (d["eligible"] & (d["y"] == 1))[idx]
        neg = (d["y"] == 0)[idx]
        ww = d["world"][idx] - 37
        vals = []
        for draw in draws:
            weights = draw[ww]
            tp = np.cumsum(weights * pos)
            require(tp[-1] > 0, "Empty resample")
            j = np.searchsorted(tp, np.ceil(849 * tp[-1] / 961)) + 1
            vals.append(np.sum(weights[:j] * neg[:j]))
        cost[k] = np.array(vals)
    return {k: np.percentile(v - cost["no_device"], [2.5, 97.5]) for k, v in cost.items()}


if __name__ == "__main__":
    save(
        OUT / "diagnostics.json",
        dict(train=cohorts(TRAIN), validation=cohorts(VAL), high=high()),
    )
