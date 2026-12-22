"""Post-selection device ablation and within-world contrasts on the frozen results."""

import numpy as np

from analysis.phase3.audit import pair
from analysis.phase3.common import SEED, VAL, read, require, save
from analysis.phase3.settlement_eval import inputs, intervals, measures
from analysis.phase3.settlement_graph import OUT, PRIVATE
from analysis.phase3.settlement_stress import threshold


def run():
    tr, tm, t = inputs(True)
    va, m, s = inputs(False)
    with np.load(PRIVATE / "stress.npz") as z:
        t["no_device"] = z["oof"]
        s["no_device"] = z["no_device"]
    ref = read(OUT / "accounts.json")
    train = measures(tr, tm, t["no_device"])
    val = measures(va, m, s["no_device"], train["threshold"])
    extra = intervals(va, m, s, "no_device")["no_device"]
    profile = {}
    rng = np.random.default_rng(SEED)
    draws = rng.integers(12, size=(10000, 12))
    for k in ["phase2", "motif", "recent", "limited", "no_device", "weighted_graph"]:
        pos = (va["y"] == 1) & va["eligible"]
        roles = m["control"]
        activity = np.rint(np.expm1(va["x"][:, :3])).astype(int)
        totals = np.zeros(2)
        for i in VAL:
            idx = np.flatnonzero((va["world"] == i) & (pos | roles))
            code = activity[idx, 0] * 100000 + activity[idx, 1] + activity[idx, 2]
            for z in np.unique(code):
                mask = idx[code == z]
                totals += pair(s[k][mask[pos[mask]]], s[k][mask[roles[mask]]])
        negative = tr["y"] == 0
        cut = threshold(t[k], negative, 0.02)
        require((t[k].astype(float)[negative] >= cut).mean() <= 0.02, "FPR policy")
        neg = va["y"] == 0
        flags = s[k].astype(float) >= cut
        per = np.array(
            [
                [
                    int(np.sum(flags & g & (va["world"] == i)))
                    for g in (pos, neg, neg & m["settlement"])
                ]
                for i in VAL
            ]
        )
        if k == "motif":
            base = per
        a = np.array((val if k == "no_device" else ref["validation"][k])["world_auc"])
        profile[k] = dict(
            activity=totals[0] / totals[1],
            pairs=totals[1],
            macro=a.mean(),
            min=a.min(),
            max=a.max(),
            threshold=cut,
            counts=per.sum(0),
        )
        if k in ("limited", "no_device"):
            profile[k]["delta"] = np.percentile(
                (per - base)[draws].sum(1), [2.5, 97.5], axis=0
            ).T
    save(
        OUT / "audit.json", dict(profile=profile, train=train, validation=val, intervals=extra)
    )
    print(profile["no_device"], flush=True)


if __name__ == "__main__":
    run()
