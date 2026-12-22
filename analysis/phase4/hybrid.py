"""Fixed base recipes. Six independent branches, leave-one-world-out inner scores."""

from time import perf_counter

import joblib
import numpy as np
from scipy.special import logit
from scipy.stats import rankdata
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from xgboost import XGBClassifier

from analysis.phase3.common import FOLDS, ROOT, SEED, VAL, graph, require, save
from analysis.phase3.heads import proposal_rows
from analysis.phase4.base import CT, P, R


def arrays(path):
    with np.load(path) as f:
        return dict(f)


def pool(x, ids, rows):
    idx = {a: i for i, a in enumerate(ids)}
    return np.array(
        [np.sort(x[[idx[a] for a in r["core"]]], axis=0)[-2:].mean(0) for r in rows]
    )


def design(j, tag):
    train = tag == "train"
    worlds = FOLDS[j] if train else VAL
    d, g = [arrays(P / f"{k}-{tag}.npz") for k in ("account", "group")]
    for data in [d, g]:
        mask = np.isin(data["w"], worlds)
        for k in data:
            data[k] = data[k][mask]
    values = []
    rows = []
    for i in worlds:
        active = graph(i)["active"]
        values.append(
            np.column_stack(
                [
                    arrays(folder / "scores/recent" / f"{j}-{i}.npz")["p"][active]
                    for folder in (CT, ROOT)
                ]
            )
        )
        rows.extend(proposal_rows(i))
    np.testing.assert_array_equal(g["ids"], [r["key"] for r in rows])
    tree, reduced, candidate = [
        arrays(P / f"{k}{j}.npz")[tag] for k in ("tree", "reduced", "candidate")
    ]
    d["x"] = np.column_stack([tree, np.vstack(values), reduced]).astype(float)
    g["x"] = np.column_stack([candidate, pool(d["x"], d["ids"], rows)])
    return d, g


def logits(x):
    return logit(x.clip(1e-6, 1 - 1e-6))


def inputs(d, kind):
    x = logits(d["x"])
    if kind in ("fusion", "family"):
        x = np.column_stack([x, d["extra"]])
    if kind == "family":
        x = np.column_stack([x, d["extra"][:, 0, None] * x[:, :3]])
    return x


def fit(d, keep):
    y = d["y"][keep]
    x = d["x"][keep]
    weights = np.array([0, 0.1, 0.25, 0.5, 0.75, 0.9, 1])
    ap = [average_precision_score(y, w * x[:, 0] + (1 - w) * x[:, 1]) for w in weights]
    bundle = {"weight": weights[np.argmax(ap)], "grid": ap}
    for kind in ["logistic", "strong", "trees", "seed2", "seed3", "cost", "fusion"] + (
        ["family"] if x.shape[1] == 5 else []
    ):
        if kind in ("trees", "seed2", "seed3"):
            m = XGBClassifier(
                n_estimators=45,
                max_depth=2,
                min_child_weight=6,
                reg_lambda=6,
                learning_rate=0.08,
                subsample=0.85,
                colsample_bytree=0.85,
                n_jobs=2,
                random_state=SEED + ["trees", "seed2", "seed3"].index(kind),
            )
        else:
            m = LogisticRegression(C=0.03 if kind == "strong" else 0.3, max_iter=700)
        scale = np.where(d["ctrl"][keep], 3.0, 1.0) if kind == "cost" else None
        bundle[kind] = m.fit(inputs(d, kind)[keep], y, sample_weight=scale)
    return bundle


def score(d, b):
    x = d["x"]
    require(np.isfinite(x).all() and ((x >= 0) & (x <= 1)).all(), "Scores")
    w = b["weight"]
    rank = np.zeros(len(x))
    for i in np.unique(d["w"]):
        mask = d["w"] == i
        rank[mask] = rankdata(x[mask], axis=0).mean(1) / (mask.sum() + 1)
    out = dict(equal=x.mean(1), weighted=w * x[:, 0] + (1 - w) * x[:, 1], rank=rank)
    for k, m in b.items():
        if k not in ("weight", "grid"):
            out[k] = m.predict_proba(inputs(d, k))[:, 1]
    return out


def calibrate(p, y):
    return (
        LogisticRegression().fit(logits(p)[:, None], y),
        IsotonicRegression(out_of_bounds="clip").fit(p, y),
    )


def mapped(m, p):
    return m[0].predict_proba(logits(p)[:, None])[:, 1], m[1].predict(p)


def train():
    tic = perf_counter()
    logs = []
    for j, held in enumerate(FOLDS):
        for task, d in zip(("account", "group"), design(j, "train"), strict=True):
            oof = {}
            for i in held:
                test = d["w"] == i
                b = fit(d, d["a"] & ~test)
                for k, p in score(d, b).items():
                    oof.setdefault(k, np.full(len(p), np.nan))[test] = p[test]
            require(all(np.isfinite(p).all() for p in oof.values()), "Incomplete inner scores")
            b = fit(d, d["a"])
            cal = {k: calibrate(p[d["a"]], d["y"][d["a"]]) for k, p in oof.items()}
            joblib.dump((b, cal), P / f"{task}{j}.joblib")
            np.savez(P / f"inner-{task}{j}.npz", **oof)
            logs.append(
                dict(
                    task=task,
                    fold=j,
                    weight=b["weight"],
                    grid=b["grid"],
                    coeff=b["logistic"].coef_[0],
                    importance=b["trees"].feature_importances_,
                )
            )
        print(j, round(perf_counter() - tic, 1), flush=True)
    save(R / "training.json", dict(seconds=perf_counter() - tic, logs=logs))


def aggregate(branches):
    return {k: np.mean([v[k] for v in branches], axis=0) for k in branches[0]}


def apply(d, bundle):
    b, cal = bundle
    out = score(d, b)
    for k, c in cal.items():
        out[k + "_platt"], out[k + "_iso"] = mapped(c, out[k])
    return out


def predict():
    for task, t in enumerate(("account", "group")):
        vals = []
        for j in range(6):
            d = design(j, "val")[task]
            vals.append(apply(d, joblib.load(P / f"{t}{j}.joblib")))
        np.savez(P / f"pred-{t}.npz", **aggregate(vals))


if __name__ == "__main__":
    train()
    predict()
