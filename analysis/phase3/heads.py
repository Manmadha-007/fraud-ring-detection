"""Candidate classifiers and fold-specific group heads. Validation only downstream."""

from time import perf_counter

import joblib
import numpy as np
import psutil
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from analysis.phase2.inputs import collect
from analysis.phase2.metrics import predictions
from analysis.phase3.common import (
    FOLDS,
    REPORT,
    ROOT,
    SEED,
    TRAIN,
    VAL,
    graph,
    read,
    require,
    require_audit,
    save,
)


def proposal_rows(world, hub=False):
    return [
        r
        for r in read(ROOT / "observed" / f"{world}.json")["records"]
        if (len(r["nodes"]) == 1) == hub
    ]


def group_matrix(rows, names, extra=None):
    a = np.array([[r["features"][n] for n in names] for r in rows], dtype=float)
    if extra is not None:
        a = np.column_stack([a, extra])
    require(np.isfinite(a).all(), "Invalid candidate values")
    return a


def pool(rows, z, mode):
    def one(idx):
        h = z[idx]
        if mode == "mean":
            return h.mean(0)
        if mode == "max":
            return h.max(0)
        return np.r_[h.mean(0), h.max(0), h.std(0)]

    return np.array([one(r["nodes"]) for r in rows])


def pair_deltas(x, y, w, fam):
    blocks = []
    for i in np.unique(w):
        for f in np.unique(fam):
            mask = (w == i) & (fam == f)
            a, b = x[mask & (y == 1)], x[mask & (y == 0)]
            if len(a) and len(b):
                blocks.append((a[:, None, :] - b[None, :, :]).reshape(-1, x.shape[1]))
    d = np.vstack(blocks)
    return np.vstack([d, -d]), np.r_[np.ones(len(d)), np.zeros(len(d))]


def model(kind):
    if kind == "rf":
        return RandomForestClassifier(
            n_estimators=120, max_depth=6, min_samples_leaf=10, random_state=SEED, n_jobs=2
        )
    if kind == "xgb":
        return XGBClassifier(
            n_estimators=60,
            max_depth=3,
            learning_rate=0.06,
            reg_lambda=4,
            subsample=0.9,
            colsample_bytree=0.9,
            n_jobs=2,
            random_state=SEED,
        )
    return make_pipeline(
        StandardScaler(), LogisticRegression(C=0.05, max_iter=500, fit_intercept=kind != "pair")
    )


def score_head(m, x):
    return m.predict_proba(x)[:, 1]


def run():
    require_audit()
    worlds = TRAIN + VAL
    by = {i: proposal_rows(i) for i in worlds}
    rows = [r for i in worlds for r in by[i]]
    w = np.array([i for i in worlds for r in by[i]])
    fam = np.array([r["family"] for r in rows])
    state = []
    for i in worlds:
        tab = read(ROOT / "labels" / f"{i}.json")
        state.extend(tab[r["key"]] for r in by[i])
    state = np.array(state)
    y = (state == "positive").astype(int)
    valid = w > 36
    labeled = state != "ambiguous"
    names = sorted(rows[0]["features"])
    result = {}
    rankings = {}
    directory = ROOT / "heads"
    directory.mkdir(exist_ok=True)

    def experiment(label, kind, cols, extra=None, train=TRAIN):
        require(set(train) <= set(TRAIN), "Group split")
        x = group_matrix(rows, cols, extra)
        a = np.isin(w, train) & labeled
        xx, yy = x[a], y[a]
        if kind == "pair":
            xx, yy = pair_deltas(xx, yy, w[a], fam[a])
        start = perf_counter()
        m = model(kind).fit(xx, yy)
        mid = perf_counter()
        scores = score_head(m, x[valid])
        end = perf_counter()
        p = directory / (label + ".joblib")
        joblib.dump(m, p)
        np.testing.assert_allclose(scores, score_head(joblib.load(p), x[valid]), atol=1e-8)
        result[label] = dict(
            input=cols,
            columns=x.shape[1],
            examples=len(yy),
            fit=mid - start,
            infer=end - mid,
            size=p.stat().st_size,
        )
        return scores

    for block in ["structure", "temporal", "financial", "history", "links"]:
        rankings[block] = experiment(
            block, "xgb", [n for n in names if n.startswith(block + "_")]
        )
    for kind in ("lr", "xgb", "rf", "pair"):
        rankings["candidate_" + kind] = experiment("candidate_" + kind, kind, names)
    rankings["no_links"] = experiment(
        "no_links", "xgb", [n for n in names if not n.startswith("links_")]
    )
    # Fixed base preset, upstream OOF on training worlds. No selected in-sample columns.
    prior = []
    for subset, tag, group in [("train", "oof", TRAIN), ("validation", "validation", VAL)]:
        d, _ = collect(subset)
        p = predictions(d, tag)["extended_xgb_base"]
        for i in group:
            g = graph(i)
            s = np.full(len(g["x"]), np.nan)
            s[g["active"]] = p[d["world"] == i]
            prior.extend([[np.mean(s[r["nodes"]]), max(s[r["nodes"]])] for r in by[i]])
    rankings["with_phase2"] = experiment("with_phase2", "xgb", names, prior)
    for mode in ("mean", "max", "combined"):
        out = []
        both = []
        for fold, held in enumerate(FOLDS):
            extra = []
            for i in worlds:
                if i in held + VAL:
                    with np.load(ROOT / "scores" / "directed" / f"{fold}-{i}.npz") as file:
                        z = file["z"]
                    extra.extend(pool(by[i], z, mode))
                else:
                    extra.extend([np.zeros(192 if mode == "combined" else 64)] * len(by[i]))
            out.append(experiment(f"embed_{mode}_{fold}", "lr", [], extra, held))
            if mode == "combined":
                both.append(experiment(f"fusion_{fold}", "lr", names, extra, held))
        rankings["embed_" + mode] = np.mean(out, axis=0)
        if both:
            rankings["fusion"] = np.mean(both, axis=0)
    metrics = {}
    for name, p in rankings.items():
        keep = labeled[valid]
        c = np.isin(state[valid], ["positive", "control"])
        metrics[name] = dict(
            ap=average_precision_score(y[valid][keep], p[keep]),
            auc=roc_auc_score(y[valid][keep], p[keep]),
            controls=roc_auc_score(y[valid][c], p[c]),
        )
    np.savez(
        ROOT / "group_scores.npz", keys=np.array([r["key"] for r in rows])[valid], **rankings
    )
    save(
        REPORT / "heads.json",
        dict(resources=result, metrics=metrics, peak=psutil.Process().memory_info().peak_wset),
    )
    print({k: round(v["ap"], 3) for k, v in metrics.items()})


if __name__ == "__main__":
    run()
