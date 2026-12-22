"""Feature blocks, permutation tests and native exact XGBoost TreeSHAP."""

import sys

import joblib
import numpy as np
import xgboost as xgb
from sklearn.metrics import average_precision_score as ap

from analysis.phase2.inputs import COLUMNS, PRIVATE, REPORT, VIEWS, collect, read, require, save
from analysis.phase2.train import fit, scores

BLOCKS = dict(
    counts=["_count"],
    money=["_value"],
    fast=["fast_onward"],
    flow=["retained_share"],
    history=["week_plus_day"],
    senders=["in_degree"],
    recipients=["out_degree"],
    repeats=["repeat_share"],
    reciprocal=["reciprocal_degree"],
    degree=["_degree"],
    exits=["exit_"],
    recency=["idle_minutes"],
)


def matrix(d, cols):
    return np.ascontiguousarray(d["x"][d["eligible"]][:, [COLUMNS.index(k) for k in cols]])


def ablation():
    tr, _ = collect("train")
    va, _ = collect("validation")
    a, b = tr["eligible"], va["eligible"]
    results = {}
    for name, terms in {"full": [], **BLOCKS}.items():
        cols = [k for k in VIEWS["extended"] if not any(t in k for t in terms)]
        model = fit("xgb", "base", matrix(tr, cols), tr["y"][a], tr["world"][a])
        results[name] = ap(va["y"][b], scores(model, matrix(va, cols)))
        print(name, round(results[name], 4), flush=True)
    save(REPORT / "ablation.json", results)


def run():
    va, _ = collect("validation")
    m = read(REPORT / "metrics.json")
    y = va["y"][va["eligible"]]
    rng = np.random.default_rng(607)
    results = {}
    for kind in ("lr", "rf", "xgb"):
        k = m["winners"][kind]
        model = joblib.load(PRIVATE / (k + ".joblib"))
        cols = VIEWS[k.split("_")[0]]
        x = matrix(va, cols)
        s = scores(model, x)
        base = ap(y, s)
        np.testing.assert_allclose(base, m["results"][k]["ap"])
        importance = model[-1].coef_[0] if kind == "lr" else model.feature_importances_
        perm = []
        for j in range(len(cols)):
            trial = x.copy()
            deltas = []
            for _ in range(3):
                trial[:, j] = rng.permutation(x[:, j])
                deltas.append(base - ap(y, scores(model, trial)))
            perm.append(np.mean(deltas))
        r = dict(names=cols, importance=importance, permutation=perm)
        if kind == "xgb":
            decision = s >= m["results"][k]["threshold"]
            chosen = {}
            for label, mask in [("FP", decision & (y == 0)), ("FN", ~decision & (y == 1))]:
                ids = np.flatnonzero(mask)
                if len(ids):
                    chosen[label] = ids[np.argsort(s[ids])[len(ids) // 2]]
            idx = np.r_[list(chosen.values()), rng.choice(len(x), 3000, replace=False)].astype(
                int
            )
            mat = xgb.DMatrix(x[idx], nthread=3)
            booster = model.get_booster()
            kwargs = dict(iteration_range=(0, len(booster.get_dump())))
            phi = booster.predict(mat, pred_contribs=True, **kwargs)
            np.testing.assert_allclose(
                phi.sum(axis=1), booster.predict(mat, output_margin=True, **kwargs), atol=1e-4
            )
            r["shap"] = np.abs(phi[len(chosen) :, :-1]).mean(axis=0)
            r["examples"] = {
                key: dict(
                    probability=round(float(s[val]), 3),
                    bias=round(float(phi[i, -1]), 3),
                    contributions={
                        cols[j]: round(float(phi[i, j]), 3)
                        for j in np.argsort(-abs(phi[i, :-1]))[:4]
                    },
                )
                for i, (key, val) in enumerate(chosen.items())
            }
        results[kind] = r
    ab = read(REPORT / "ablation.json")
    require(
        abs(ab["full"] - m["results"]["extended_xgb_base"]["ap"]) < 1e-6,
        "Ablation baseline changed",
    )
    save(REPORT / "explain.json", results)


if __name__ == "__main__":
    if "--ablate" in sys.argv:
        ablation()
    else:
        run()
