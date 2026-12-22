"""Sensitivity to device outages, local review capacity and explicit false-positive budgets."""

import joblib
import numpy as np
from xgboost import XGBClassifier

from analysis.phase2.metrics import counts, top
from analysis.phase3.common import FOLDS, REPORT, TRAIN, VAL, read, require, save
from analysis.phase3.heads import score_head
from analysis.phase3.settlement_eval import inputs, measures
from analysis.phase3.settlement_fit import matrices
from analysis.phase3.settlement_graph import OUT, PRIVATE


def threshold(p, negative, rate):
    """Strictly exclude ties at the first disallowed score."""
    allowed = int(rate * negative.sum())
    return float(np.nextafter(float(np.sort(p[negative])[::-1][allowed]), np.inf))


def policy(d, m, hit):
    valid = d["eligible"]
    neg = d["y"] == 0
    return dict(
        counts(d["y"][valid], hit[valid]),
        settlement=int(np.sum(neg & m["settlement"] & hit)),
        flags=int(hit.sum()),
        families=[int((hit & m[k] & valid).sum()) for k in ("relay", "cycle", "distribution")],
    )


def run():
    spec = read(PRIVATE / "spec.json")["account"]["limited"]
    cols = spec["columns"]
    no = [k for k in cols if not k.startswith("device_")]
    train, names = matrices(TRAIN)
    x, keys, y, a, _, w = train["account"]
    x = x[:, [names["account"].index(k) for k in no]]
    oof = np.full(len(w), np.nan)
    for held in [*FOLDS, ()]:
        test = np.isin(w, held)
        fit = a & ~test
        clf = XGBClassifier(**read(REPORT / "search.json")["account"]["choice"]).fit(
            x[fit], y[fit].astype(int)
        )
        if held:
            oof[test] = score_head(clf, x[test])
    require(np.isfinite(oof).all(), "Partial OOF")
    joblib.dump(clf, PRIVATE / "no_device.joblib")
    tr, _, s = inputs(True)
    np.testing.assert_array_equal(tr["account"], keys)
    s["no_device"] = oof
    d, m, v = inputs(False)
    val, schema = matrices(VAL)
    xx, vkeys, *_ = val["account"]
    np.testing.assert_array_equal(vkeys, d["account"])
    v["no_device"] = score_head(clf, xx[:, [schema["account"].index(k) for k in no]])
    selected = joblib.load(PRIVATE / "account-limited.joblib")
    data = xx[:, [schema["account"].index(k) for k in cols]]
    np.testing.assert_allclose(score_head(selected, data), v["limited"])
    data[:, [k.startswith("device_") for k in cols]] = 0
    v["outage"] = score_head(selected, data)
    s["outage"] = s["limited"]
    results = {}
    for k in ["phase2", "motif", "recent", "limited", "hard", "no_device", "outage"]:
        p = v[k]
        policies = {}
        for rate in [0.01, 0.02, 0.03]:
            t = threshold(s[k], tr["y"] == 0, rate)
            policies[str(rate)] = dict(threshold=t, **policy(d, m, p.astype(float) >= t))
        cut = read(PRIVATE / "policy.json")["thresholds"].get(
            k, read(PRIVATE / "policy.json")["thresholds"]["limited"]
        )
        hit = top(p, d["world"], 150)
        per = [
            int(np.sum(hit & (d["world"] == i) & (d["y"] == 0) & m["settlement"])) for i in VAL
        ]
        base = measures(d, m, p, cut)
        results[k] = dict(
            ap=base["ap"],
            roles=base["roles"],
            local=policy(d, m, hit),
            per_world=per,
            policies=policies,
            yield_curve=base["yield_curve"],
        )
    save(OUT / "stress.json", results)
    save(
        PRIVATE / "stress_policy.json",
        dict(
            no_device=no,
            thresholds={
                k: {rate: r["threshold"] for rate, r in v["policies"].items()}
                for k, v in results.items()
            },
        ),
    )
    np.savez(PRIVATE / "stress.npz", oof=oof, no_device=v["no_device"], outage=v["outage"])
    print(results["outage"]["roles"], results["no_device"]["roles"], flush=True)


if __name__ == "__main__":
    run()
