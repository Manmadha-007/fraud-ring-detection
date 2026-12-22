"""Preselect on out-of-fold scores and run paired comparisons on validation."""

import numpy as np

from analysis.phase2.metrics import top
from analysis.phase3.common import FOLDS, TRAIN, VAL, graph, require, save
from analysis.phase3.context_features import OUT, PRIOR, PRIVATE
from analysis.phase3.context_fit import VARIANTS
from analysis.phase3.settlement_eval import inputs, intervals, measures
from analysis.phase3.settlement_queues import compare
from analysis.phase3.settlement_stress import policy, threshold


def get(training):
    d, m, prior = inputs(training)
    split = "oof" if training else "validation"
    p = {k: prior[k] for k in ["limited", "motif", "recent", "weighted_graph"]}
    with np.load(PRIOR / "stress.npz") as a:
        p["no_device"] = a["oof" if training else "no_device"]
    with np.load(PRIVATE / f"account-{split}.npz") as z:
        np.testing.assert_array_equal(d["account"], z["keys"])
        np.testing.assert_array_equal(d["world"], z["world"])
        p.update({k: z[k] for k in VARIANTS})
    values = []
    for i in TRAIN if training else VAL:
        active = graph(i)["active"]
        arr = []
        for j, held in enumerate(FOLDS):
            if training and i not in held:
                continue
            with np.load(PRIVATE / "scores/recent" / f"{j}-{i}.npz") as z:
                arr.append(z["p"][active])
        require(len(arr) == (1 if training else 6), "Fold coverage")
        values.extend(np.mean(arr, axis=0, dtype=float))
    p["profile_graph"] = np.array(values)
    return d, m, p


def choose(a, q):
    base = a["no_device"]
    valid = [
        k
        for k in ["no_device", *VARIANTS, "profile_graph"]
        if a[k]["ap"] >= 0.95 * base["ap"]
        and a[k]["yield_curve"]["45"]["fp"] <= 1.05 * base["yield_curve"]["45"]["fp"]
    ]
    acct = min(valid, key=lambda k: (a[k]["yield_curve"]["45"]["settlement"], -a[k]["roles"]))
    opts = ["group_context", *["new_" + k for k in VARIANTS]]
    valid = [
        k
        for k in opts
        if all(
            q[f"{k}/{n}"]["hits"] >= 0.97 * q[f"group_context/{n}"]["hits"] for n in (10, 25)
        )
    ]
    group = min(valid, key=lambda k: sum(q[f"{k}/{n}"]["settlement"] for n in (10, 25)))
    return dict(account=acct, group=group)


def run():
    require((PRIVATE / "models/recent/manifest.json").is_file(), "Missing graph fits")
    d, m, p = get(True)
    tr = {k: measures(d, m, v) for k, v in p.items()}
    cutoffs = {k: threshold(v, d["y"] == 0, 0.02) for k, v in p.items()}
    tg = compare(True, PRIVATE, "group_context")
    selected = choose(tr, tg["queue"])
    save(PRIVATE / "selection.json", dict(selected=selected, cutoffs=cutoffs))
    print(selected, flush=True)
    d, m, p = get(False)
    a = {}
    for k, v in p.items():
        r = measures(d, m, v, tr[k]["threshold"])
        r["fpr2"] = policy(d, m, v.astype(float) >= cutoffs[k])
        r["local"] = policy(d, m, top(v, d["world"], 150))
        a[k] = r
        print(
            k, round(r["ap"], 4), round(r["roles"], 4), r["yield_curve"]["45"]["fp"], flush=True
        )
    require(a["no_device"]["yield_curve"]["45"]["fp"] == 846, "Baseline drift")
    np.savez(
        PRIVATE / "scores.npz",
        ids=d["account"],
        **{k: p[k] for k in [*VARIANTS, "profile_graph"]},
    )
    g = compare(False, PRIVATE, "group_context")
    require(g["queue"]["group_context/25"]["hits"] == 89, "Candidate drift")
    save(OUT / "accounts.json", dict(train=tr, validation=a, selected=selected))
    save(OUT / "groups.json", dict(train=tg, validation=g))
    ci = intervals(d, m, p, selected["account"], baseline="no_device", models=list(p))
    save(OUT / "intervals.json", ci)


if __name__ == "__main__":
    run()
