"""Resample validation worlds as units. Recompute pooled AP and role AUC."""

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from analysis.phase2.inputs import collect
from analysis.phase3.common import (
    REPORT,
    ROOT,
    SEED,
    VAL,
    graph,
    population,
    require,
    save,
)


def pooled(y, p, w, draws, ap):
    order = np.argsort(-p)
    ends = np.r_[np.flatnonzero(np.diff(p[order])), len(p) - 1]
    vals = []
    for row in draws:
        weight = row[w[order] - 37]
        tp = np.cumsum(weight * y[order])[ends]
        fp = np.cumsum(weight)[ends] - tp
        dt = np.diff(tp, prepend=0)
        if ap:
            vals.append(np.sum(dt * tp / np.maximum(tp + fp, 1)) / tp[-1])
        else:
            vals.append(1 - np.sum(dt * (fp + np.r_[0, fp[:-1]])) / (2.0 * tp[-1] * fp[-1]))
    expected = (average_precision_score if ap else roc_auc_score)(y, p)
    require(abs(expected - vals[0]) < 1e-9, "Bootstrap implementation")
    return np.array(vals)


def run():
    d, _ = collect("validation")
    y = d["y"]
    b = d["eligible"]
    control = np.concatenate([population(i)["control"][graph(i)["active"]] for i in VAL])
    rng = np.random.default_rng(SEED)
    draws = np.vstack([np.ones(12, int), rng.multinomial(12, np.full(12, 1 / 12), 1000)])
    result = {}
    with np.load(ROOT / "validation.npz") as z:
        np.testing.assert_array_equal(d["account"], z["account"])
        for name in ["extended_xgb_alt", "directed", "recent", "long", "motif"]:
            result[name] = {}
            for metric, mask in [("ap", b), ("roles", control | (b & (y == 1)))]:
                vals = pooled(y[mask], z[name][mask], d["world"][mask], draws, metric == "ap")
                result[name][metric] = vals
    base = result["extended_xgb_alt"]
    out = {}
    for name, rec in result.items():
        out[name] = {}
        for k, v in rec.items():
            out[name][k] = np.percentile(v[1:], [2.5, 97.5])
            out[name][k + "_delta"] = np.percentile((v - base[k])[1:], [2.5, 97.5])
    save(REPORT / "uncertainty.json", out)
    print(out["motif"])


if __name__ == "__main__":
    run()
