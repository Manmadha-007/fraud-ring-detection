"""Fixed candidate paths cross-fitted by whole worlds. No validation selection here."""

import threading
import time

import joblib
import numpy as np
import psutil
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from analysis.phase2.inputs import COLUMNS, PRIVATE, VIEWS, collect, read, require, save

SEED = 4627
CONFIGS = {
    "prior": ["base"],
    "lr": ["base", "alt", "weighted", "hard"],
    "rf": ["base", "alt", "weighted", "hard"],
    "xgb": ["base", "alt", "weighted", "hard"],
    "iso": ["base", "alt"],
}


def scores(model, x):
    require(
        x.ndim == 2 and x.shape[1] == model.n_features_in_ and np.isfinite(x).all(),
        "Missing features",
    )
    if isinstance(model, IsolationForest):
        return -model.score_samples(x)
    return model.predict_proba(x)[:, 1].astype(float)


def folds(world, count):
    groups = np.unique(world)
    require(len(groups) >= count and min(groups) >= 1 and max(groups) <= 36, "Train only")
    for block in np.array_split(groups, count):
        out = np.isin(world, block)
        yield ~out, out


def weights(y, policy, mined=None):
    w = np.ones(len(y))
    if policy in ("weighted", "hard"):
        w[y == 1] = (y == 0).sum() / y.sum()
    if policy == "hard":
        w[mined] *= 3
    return w


def miner(x, y, w):
    raw = np.full(len(y), np.nan)
    for a, b in folds(w, 3):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=0.2, max_iter=300))
        m.fit(x[a], y[a])
        raw[b] = scores(m, x[b])
    require(np.isfinite(raw).all(), "Mining incomplete")
    return (y == 0) & (raw >= np.quantile(raw[y == 0], 0.95))


def fit(kind, policy, x, y, world, mined=None):
    require(max(world) <= 36 and min(world) >= 1, "Train only")
    alt = policy == "alt"
    sw = weights(y, policy, mined)
    if kind == "prior":
        return DummyClassifier(strategy="prior").fit(x, y)
    if kind == "lr":
        return make_pipeline(
            StandardScaler(), LogisticRegression(C=2 if alt else 0.1, max_iter=350)
        ).fit(x, y, logisticregression__sample_weight=sw)
    if kind == "rf":
        return RandomForestClassifier(
            n_estimators=56 if alt else 36,
            max_depth=14 if alt else 9,
            min_samples_leaf=6 if alt else 18,
            n_jobs=3,
            random_state=SEED,
        ).fit(x, y, sample_weight=sw)
    if kind == "iso":
        return IsolationForest(
            n_estimators=72 if alt else 48,
            max_samples=1024 if alt else 256,
            random_state=SEED,
            n_jobs=3,
        ).fit(x)
    require(kind == "xgb", "Model")
    params = dict(
        max_depth=6 if alt else 4,
        learning_rate=0.08 if alt else 0.13,
        subsample=0.8 if alt else 0.95,
        colsample_bytree=0.82 if alt else 1,
        reg_lambda=5 if alt else 2,
        random_state=SEED,
        n_jobs=3,
        tree_method="hist",
        eval_metric="aucpr",
    )
    # Same unweighted stopping procedure for matched cost interventions.
    inner, stop = next(folds(world, 5))
    trial = XGBClassifier(**params, n_estimators=150, early_stopping_rounds=12)
    trial.fit(x[inner], y[inner], eval_set=[(x[stop], y[stop])], verbose=False)
    return XGBClassifier(**params, n_estimators=trial.best_iteration + 1).fit(
        x, y, sample_weight=sw
    )


def fit_set(view):
    tr, _ = collect("train")
    va, _ = collect("validation")
    cols = [COLUMNS.index(k) for k in VIEWS[view]]
    x, v = [np.ascontiguousarray(d["x"][:, cols]) for d in [tr, va]]
    y, w = tr["y"], tr["world"]
    eligible = tr["eligible"]
    partitions = [*list(folds(w, 6)), (np.ones(len(y), bool), None)]
    keys = [
        f"{kind}_{p}"
        for kind in CONFIGS
        for p in CONFIGS[kind]
        if view == "local" or kind != "prior"
    ]
    oof = {k: np.full(len(y), np.nan) for k in keys}
    valid = {}
    history = []
    for j, (a, b) in enumerate(partitions):
        a = a & eligible
        start = time.perf_counter()
        hard = miner(x[a], y[a], w[a])
        print(view, j, "mined", hard.sum(), flush=True)
        mining = time.perf_counter() - start
        for key in keys:
            kind, p = key.split("_")
            target = v if b is None else x[b]
            proc = psutil.Process()
            peak = [proc.memory_info().rss]
            done = threading.Event()

            def monitor(event=done, usage=peak, process=proc):
                while not event.wait(0.05):
                    usage[0] = max(usage[0], process.memory_info().rss)

            t = threading.Thread(target=monitor, daemon=True)
            t.start()
            tic = time.perf_counter()
            model = fit(kind, p, x[a], y[a], w[a], hard)
            mid = time.perf_counter()
            pred = scores(model, target)
            end = time.perf_counter()
            done.set()
            t.join()
            record = dict(
                key=key,
                fold=j,
                fit=mid - tic,
                infer=end - mid,
                peak=peak[0],
                mining=mining if p == "hard" else 0,
                trees=model.n_estimators if kind in ("rf", "xgb", "iso") else 0,
            )
            require(
                np.isfinite(pred).all() and ((pred >= 0) & (pred <= 1)).all(), "Score range"
            )
            if b is None:
                path = PRIVATE / (view + "_" + key + ".joblib")
                joblib.dump(model, path)
                record["bytes"] = path.stat().st_size
                np.testing.assert_allclose(scores(joblib.load(path), v), pred, atol=1e-7)
                valid[key] = pred
            else:
                require(np.isnan(oof[key][b]).all(), "Duplicate fold")
                oof[key][b] = pred
            history.append(record)
            del model
        print(view, j, "seconds", round(time.perf_counter() - start, 2), flush=True)
    for split, data, result in [("oof", tr, oof), ("validation", va, valid)]:
        require(all(np.isfinite(s).all() for s in result.values()), "Incomplete predictions")
        np.savez(
            PRIVATE / (view + "_" + split + ".npz"),
            world=data["world"],
            account=data["account"],
            fold=(data["world"] - 1) // 6
            if split == "oof"
            else np.full(len(data["world"]), -1),
            **result,
        )
        np.savez(PRIVATE / (split + "_targets.npz"), y=data["y"], eligible=data["eligible"])
    save(PRIVATE / (view + "_history.json"), history)


if __name__ == "__main__":
    import sys

    require(
        read(PRIVATE / "verified.json")["training"]["positive"] == 2739, "Check inputs first"
    )
    for name in sys.argv[1:] or VIEWS:
        fit_set(name)
