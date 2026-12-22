"""Account-level diagnostics. Calibration maps trained on cross-fitted scores only."""

import joblib
import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    auc,
    average_precision_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

from analysis.phase2.inputs import (
    COLUMNS,
    PRIVATE,
    REPORT,
    SOURCE,
    allowed,
    collect,
    read,
    require,
    save,
)


def predictions(d, split):
    result = {}
    for view in ("local", "extended"):
        with np.load(PRIVATE / f"{view}_{split}.npz") as a:
            for k in ("world", "account"):
                np.testing.assert_array_equal(d[k], a[k])
            if split == "oof":
                np.testing.assert_array_equal(a["fold"], (d["world"] - 1) // 6)
            for key in a.files:
                if key not in ("world", "account", "fold"):
                    result[view + "_" + key] = a[key]
    with np.load(PRIVATE / f"{split}_targets.npz") as data:
        for k in ["eligible", "y"]:
            np.testing.assert_array_equal(data[k], d[k])
    require(
        len(result) == 29
        and all(s.shape == d["y"].shape and np.isfinite(s).all() for s in result.values()),
        "OOF alignment",
    )
    return result


def cohorts(d):
    ids = d["account"]
    groups = {}
    for w in np.unique(d["world"]):
        t = read(SOURCE / "truth" / allowed(w))
        for k, v in t["benign_cohorts"].items():
            groups.setdefault(k, set()).update(v)
        for e in t["episodes"]:
            groups.setdefault(e["family"], set()).update(e["core"])
        groups.setdefault("payout_control", set()).update(
            e["collector"] for e in t["controls"] if e["family"] == "distribution"
        )
    masks = {k: np.isin(ids, list(v)) for k, v in groups.items()}
    x = d["x"]
    masks["fast"] = x[:, COLUMNS.index("day_fast_onward")] > 0
    masks["repeat"] = x[:, COLUMNS.index("week_plus_day_repeat_share")] > 0
    masks["busy_merchant"] = masks["merchant"] & (
        x[:, COLUMNS.index("day_received_count")] >= np.log1p(10) - 1e-6
    )
    masks["ordinary"] = ~(
        masks["settlement"]
        | masks["merchant"]
        | masks["ecommerce"]
        | masks["payment_processor"]
        | masks["subscription"]
        | masks["payroll"]
    )
    return masks


def div(n, d):
    return float(n / d) if d else 0.0


def counts(y, p):
    tp = int(y[p].sum())
    fp = int(p.sum()) - tp
    fn = int(y.sum()) - tp
    tn = len(y) - tp - fp - fn
    r = div(tp, tp + fn)
    spec = div(tn, tn + fp)
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        alerts=tp + fp,
        acc=(tp + tn) / len(y),
        balanced=(r + spec) / 2,
        precision=div(tp, tp + fp),
        recall=r,
        f1=div(2 * tp, 2 * tp + fp + fn),
        f2=div(5 * tp, 5 * tp + fp + 4 * fn),
        specificity=spec,
        fpr=1 - spec,
        fnr=1 - r,
        mcc=div(tp * tn - fp * fn, ((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)) ** 0.5),
    )


def skill(y, s):
    p, r, _ = precision_recall_curve(y, s)
    return dict(ap=average_precision_score(y, s), roc=roc_auc_score(y, s), pr=auc(r, p))


def operating(y, s):
    p, r, t = precision_recall_curve(y, s)
    return {
        name: t[
            np.argmax(
                (1 + b * b) * p[:-1] * r[:-1] / np.maximum(1e-12, b * b * p[:-1] + r[:-1])
            )
        ]
        for name, b in [("F0.5", 0.5), ("F1", 1), ("F2", 2)]
    }


def top(scores, world, k):
    hit = np.zeros(len(scores), bool)
    for w in np.unique(world):
        idx = np.flatnonzero(world == w)
        hit[idx[np.argsort(-scores[idx], kind="stable")[:k]]] = True
    return hit


def summarize(d, s, m, threshold):
    y = d["y"]
    ok = d["eligible"]
    pred = s >= threshold
    result = counts(y[ok], pred[ok]) | skill(y[ok], s[ok])
    result.update(
        full=counts(y, pred) | skill(y, s),
        fp1000=1000 * result["fp"] / len(y),
        flagged=int(pred.sum()),
        threshold=threshold,
    )
    result["groups"] = {}
    for name, mask in m.items():
        fam = name in ("relay", "cycle", "distribution")
        subset = mask & (ok if fam else y == 0)
        result["groups"][name] = [int(sum(subset & pred)), int(sum(subset))]
    result["budget"] = {str(k): counts(y, top(s, d["world"], k)) for k in (10, 25)}
    return result


def reliability(y, p):
    return dict(
        brier=float(np.mean((y - p) ** 2)),
        bins=[
            [float(p[idx].mean()), float(y[idx].mean()), len(idx)]
            for i in range(10)
            if (idx := np.flatnonzero(np.minimum(9, (10 * p).astype(int)) == i)).size
        ],
    )


def calibrated(x, y, v):
    # Train on raw OOF probabilities only. Return validation probabilities.
    logistic = LogisticRegression(C=1, max_iter=500).fit(x[:, None], y)
    iso = IsotonicRegression(out_of_bounds="clip").fit(x, y)
    return (logistic, iso), dict(
        raw=v, sigmoid=logistic.predict_proba(v[:, None])[:, 1], isotonic=iso.predict(v)
    )


def curve(x, y):
    i = np.unique(np.linspace(0, len(x) - 1, min(len(x), 240)).astype(int))
    return [x[i], y[i]]


def run():
    tr, ts = collect("train")
    va, vs = collect("validation")
    a, b = tr["eligible"], va["eligible"]
    o = predictions(tr, "oof")
    v = predictions(va, "validation")
    u, y = tr["y"][a], va["y"][b]
    groups = cohorts(va)
    results = {}
    hist = {}
    for view in ("local", "extended"):
        for rec in read(PRIVATE / (view + "_history.json")):
            hist.setdefault(view + "_" + rec["key"], []).append(rec)
    for name, raw in o.items():
        z, s = raw[a], v[name][b]
        fs = (tr["world"][a] - 1) // 6
        fold = [average_precision_score(u[fs == i], z[fs == i]) for i in range(6)]
        threshold = operating(u, z)
        if "prior" in name:
            threshold = dict.fromkeys(threshold, 0.5)
        r = summarize(va, v[name], groups, threshold["F1"])
        r.update(
            cv=skill(u, z),
            fold=fold,
            world_ap=[
                average_precision_score(y[j], s[j])
                for i in range(37, 49)
                if (j := va["world"][b] == i).any()
            ],
            policies={k: counts(y, s >= t) | dict(threshold=t) for k, t in threshold.items()},
        )
        if "_iso_" not in name:
            cal, probs = calibrated(z, u, s)
            joblib.dump(cal, PRIVATE / (name + "_cal.joblib"))
            r["calibration"] = {k: reliability(y, p) for k, p in probs.items()}
        fpr, tpr, _ = roc_curve(y, s)
        p, rec, t = precision_recall_curve(y, s)
        r["plots"] = dict(
            roc=curve(fpr, tpr),
            pr=curve(rec, p),
            precision=curve(t, p[:-1]),
            recall=curve(t, rec[:-1]),
            f1=curve(t, 2 * p[:-1] * rec[:-1] / np.maximum(1e-12, p[:-1] + rec[:-1])),
            hist=[np.histogram(s[y == i], bins=25, range=(0, 1))[0] for i in (0, 1)],
        )
        resources = hist[name]
        r.update(
            timing=resources[-1],
            cv_seconds=sum(e["fit"] + e["mining"] for e in resources[:-1]),
            peak=max(e["peak"] for e in resources),
        )
        results[name] = r
    winners = {
        kind: max(
            (k for k in results if "_" + kind + "_" in k),
            key=lambda k: np.mean(results[k]["fold"]),
        )
        for kind in ("prior", "lr", "rf", "xgb", "iso")
    }
    keys = list(winners.values())[1:]
    best = max(keys[:3], key=lambda k: results[k]["ap"])
    for name in keys:
        rng = np.random.default_rng(327)
        worlds = [np.flatnonzero(va["world"][b] == i) for i in range(37, 49)]
        aps = []
        for _ in range(300):
            j = np.concatenate([worlds[i] for i in rng.integers(12, size=12)])
            aps.append(average_precision_score(y[j], v[name][b][j]))
        results[name]["ci"] = np.quantile(aps, [0.025, 0.975])
    corr = np.corrcoef([o[k][a] for k in keys])
    save(
        REPORT / "metrics.json",
        dict(
            results=results,
            winners=winners,
            best=best,
            corr=corr,
            keys=keys,
            train=ts,
            validation=vs,
        ),
    )
    print(winners, best, flush=True)


if __name__ == "__main__":
    run()
