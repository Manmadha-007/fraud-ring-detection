"""Six-fold out-of-world comparisons. No private indicators at inference."""

from time import perf_counter

import joblib
import numpy as np
from xgboost import XGBClassifier

from analysis.phase1.loader import checked
from analysis.phase3.common import (
    FOLDS,
    OUT,
    REPORT,
    ROOT,
    SEED,
    TRAIN,
    VAL,
    allowed,
    graph,
    population,
    read,
    require,
    save,
)
from analysis.phase3.heads import model, score_head
from analysis.phase3.settlement_features import features
from analysis.phase3.settlement_graph import PRIVATE, verify


def matrices(worlds):
    data = {"account": [], "group": []}
    for i in worlds:
        g = graph(i)
        ids = read(checked(OUT, allowed(i)))["accounts"]
        rows = read(ROOT / "observed" / f"{i}.json")["records"]
        x, names, group, cols = features(g, ids, rows)
        t = population(i)
        m = g["active"]
        data["account"].append(
            (
                x[m],
                np.asarray(ids)[m],
                t["core"][m],
                t["eligible"][m],
                t["control"][m],
                np.full(m.sum(), i),
            )
        )
        keys = np.asarray([r["key"] for r in rows if len(r["nodes"]) >= 2])
        tab = read(ROOT / "labels" / f"{i}.json")
        labels = np.asarray([tab[k] for k in keys])
        data["group"].append(
            (
                group,
                keys,
                labels == "positive",
                labels != "ambiguous",
                labels == "control",
                np.full(len(group), i),
            )
        )
        schema = dict(account=names, group=cols)
        if i == worlds[0]:
            first = schema
        require(schema == first, "Schema changed")
    return {
        k: tuple(map(np.concatenate, zip(*rows, strict=True))) for k, rows in data.items()
    }, first


def fit(task, data, names):
    x, keys, y, valid, control, w = data
    require(not np.any(control & y), "Control overlap")
    options = [("context", 1), ("moderate", 1.5), ("hard", 3), ("shallow", 1), ("limited", 1)]
    if task == "group":
        options.extend([("reference", 1), ("linear", 1)])
    spec = {}
    scores = {}
    for label, weight in options:
        start = perf_counter()
        if task == "account":
            kw = read(REPORT / "search.json")["account"]["choice"]
        else:
            kw = dict(
                n_estimators=60,
                max_depth=3,
                learning_rate=0.06,
                reg_lambda=4,
                subsample=0.9,
                colsample_bytree=0.9,
                n_jobs=2,
                random_state=SEED,
            )
        if label == "shallow":
            kw.update(max_depth=1, n_estimators=140, min_child_weight=8)
        cols = names
        if label == "limited":
            cols = [
                k
                for k in names
                if not k.startswith(
                    ("temporal_", "financial_", "history_", "links_", "prior_", "beneficiary_")
                )
            ]
        if label == "reference":
            cols = names[:28]
        values = x[:, [names.index(k) for k in cols]]
        oof = np.full(len(w), np.nan)
        for fold in [*FOLDS, ()]:
            hold = np.isin(w, fold)
            fit_mask = valid & ~hold
            m = model("lr") if label == "linear" else XGBClassifier(**kw)
            args = (
                {}
                if weight == 1
                else {"sample_weight": np.where(control[fit_mask], weight, 1.0)}
            )
            m.fit(values[fit_mask], y[fit_mask].astype(int), **args)
            if fold:
                oof[hold] = score_head(m, values[hold])
        require(np.isfinite(oof).all(), "Missing OOF")
        scores[label] = oof
        p = PRIVATE / f"{task}-{label}.joblib"
        joblib.dump(m, p)
        np.testing.assert_allclose(
            score_head(m, values[:128]), score_head(joblib.load(p), values[:128])
        )
        spec[label] = dict(
            columns=cols, weight=weight, seconds=perf_counter() - start, bytes=p.stat().st_size
        )
        print(task, label, round(spec[label]["seconds"], 2), flush=True)
    np.savez(PRIVATE / f"{task}-oof.npz", keys=keys, world=w, **scores)
    return spec


def run():
    verify()
    train, schema = matrices(TRAIN)
    spec = {k: fit(k, v, schema[k]) for k, v in train.items()}
    save(PRIVATE / "spec.json", spec)
    validation, cols = matrices(VAL)
    require(schema == cols, "Validation schema mismatch")
    for task, (x, keys, _, _, _, w) in validation.items():
        preds = {}
        for label, cfg in spec[task].items():
            m = joblib.load(PRIVATE / f"{task}-{label}.joblib")
            preds[label] = score_head(m, x[:, [cols[task].index(c) for c in cfg["columns"]]])
        np.savez(PRIVATE / f"{task}-validation.npz", keys=keys, world=w, **preds)


if __name__ == "__main__":
    run()
