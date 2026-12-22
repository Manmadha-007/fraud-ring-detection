"""Regenerate Phase 3 fold predictors for exactly matched downstream features."""

import joblib
import numpy as np
from xgboost import XGBClassifier

from analysis.phase3.common import (
    FOLDS,
    REPORT,
    ROOT,
    TRAIN,
    VAL,
    digest,
    graph,
    population,
    read,
    require,
    save,
    split,
)
from analysis.phase3.context_eval import get
from analysis.phase3.context_features import PRIOR
from analysis.phase3.context_features import PRIVATE as CT
from analysis.phase3.context_fit import load_data
from analysis.phase3.heads import model, score_head
from analysis.phase3.settlement_eval import measures

P = ROOT.parent / "phase4"
R = REPORT.parent / "phase4"


def verify():
    for folder in (ROOT, PRIOR, CT):
        for k, v in read(folder / "manifest.json")["files"].items():
            require(digest(folder / k) == v, "Artifact drift " + k)
    d, m, s = get(False)
    a = {
        k: measures(d, m, s[k], 0.5)
        for k in (
            "no_device",
            "profile_graph",
            "limited",
            "recent",
            "weighted_graph",
            "history",
        )
    }
    require(
        a["no_device"]["budget"]["tp"] == 580
        and a["no_device"]["yield_curve"]["45"]["fp"] == 846,
        "Account drift",
    )
    save(R / "baseline.json", a)
    print("Verified", flush=True)


def run():
    verify()
    train, t = load_data(TRAIN)
    val, v = load_data(VAL)
    schema = read(PRIOR / "spec.json")
    names = dict(
        tree=read(PRIOR / "stress_policy.json")["no_device"],
        reduced=schema["account"]["limited"]["columns"],
        candidate=schema["group"]["context"]["columns"],
    )
    save(P / "columns.json", names)
    for key, cols in names.items():
        task = "group" if key == "candidate" else "account"
        y, a, w, ids = t[task]
        ix = [list(train[task + "_cols"]).index(c) for c in cols]
        x = train[task][:, ix]
        xx = val[task][:, ix]
        with np.load(PRIOR / f"{task}-oof.npz") as f:
            np.testing.assert_array_equal(ids, f["keys"])
            ref = f["context" if key == "candidate" else "limited"]
        if key == "tree":
            with np.load(PRIOR / "stress.npz") as f:
                ref = f["oof"]
        for j, held in enumerate(FOLDS):
            test = np.isin(w, held)
            keep = ~test & a
            clf = (
                model("xgb")
                if task == "group"
                else XGBClassifier(**read(REPORT / "search.json")["account"]["choice"])
            )
            clf.fit(x[keep], y[keep])
            p = score_head(clf, x[test])
            np.testing.assert_allclose(p, ref[test], atol=1e-6)
            joblib.dump(clf, P / f"{key}{j}.joblib")
            np.savez(P / f"{key}{j}.npz", train=p, val=score_head(clf, xx))
        print(key, flush=True)
    for path in [ROOT, CT]:
        for j, r in enumerate(read(path / "models/recent/manifest.json")):
            require(
                [r[k] for k in ("fit", "stop", "held")] == list(map(list, split(j))),
                "Fold drift",
            )
    for tag, data, target, worlds in [("train", train, t, TRAIN), ("val", val, v, VAL)]:
        for task, (y, a, w, ids) in target.items():
            cols = list(data[task + "_cols"])
            if task == "account":
                ctrl = np.concatenate(
                    [population(i)["control"][graph(i)["active"]] for i in worlds]
                )
                extra = data[task][
                    :,
                    [
                        cols.index(k)
                        for k in [
                            "day_received_count",
                            "day_sent_count",
                            "relay_count",
                            "cycle_count",
                            "distribution_count",
                        ]
                    ],
                ]
            else:
                tab = {
                    k: b for i in worlds for k, b in read(ROOT / "labels" / f"{i}.json").items()
                }
                ctrl = np.array([tab[k] == "control" for k in ids])
                extra = data[task][
                    :,
                    [
                        cols.index(k)
                        for k in ["structure_cycle", "structure_size", "temporal_span"]
                    ],
                ]
            np.savez(P / f"{task}-{tag}.npz", y=y, a=a, w=w, ids=ids, ctrl=ctrl, extra=extra)


if __name__ == "__main__":
    run()
