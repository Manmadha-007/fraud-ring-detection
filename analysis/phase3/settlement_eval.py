"""Training-only operating decisions and matched validation workload diagnostics."""

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from analysis.phase2.inputs import collect
from analysis.phase2.metrics import cohorts, counts, predictions
from analysis.phase3.common import (
    FOLDS,
    REPORT,
    ROOT,
    SEED,
    TRAIN,
    VAL,
    graph,
    population,
    read,
    require,
    save,
)
from analysis.phase3.settlement_graph import OUT, PRIVATE
from analysis.phase3.uncertainty import pooled


def prefix(p, positive, target):
    """Retrospective exact yield. Stable order for equal scores."""
    order = np.argsort(-p, kind="stable")
    indices = order[np.flatnonzero(positive[order])]
    require(0 < target <= len(indices), "Invalid yield")
    end = indices[target - 1]
    mask = np.zeros(len(p), bool)
    mask[order[: np.flatnonzero(order == end)[0] + 1]] = True
    return mask, float(p[end])


def inputs(training):
    split = "oof" if training else "validation"
    worlds = TRAIN if training else VAL
    d, _ = collect("train" if training else "validation")
    with np.load(PRIVATE / f"account-{split}.npz") as data:
        np.testing.assert_array_equal(data["keys"], d["account"])
        np.testing.assert_array_equal(data["world"], d["world"])
        pred = {k: data[k] for k in data.files if k not in ("keys", "world")}
    pred["phase2"] = predictions(d, split)["extended_xgb_alt"]
    with np.load(ROOT / "account.npz") as z:
        np.testing.assert_array_equal(z["world" if training else "validation"], d["world"])
        pred["motif"] = z["oof" if training else "p"]
    controls = []
    graphs = {"recent": ROOT, "weighted_graph": PRIVATE}
    for name, path in graphs.items():
        acc = []
        for i in worlds:
            m = graph(i)["active"]
            if name == "recent":
                controls.extend(population(i)["control"][m])
            vals = []
            for j, held in enumerate(FOLDS):
                if training and i not in held:
                    continue
                with np.load(path / "scores" / "recent" / f"{j}-{i}.npz") as data:
                    vals.append(data["p"][m])
            require(len(vals) == (1 if training else 6), "Unexpected graph coverage")
            acc.extend(np.mean(vals, axis=0, dtype=float))
        pred[name] = np.array(acc)
    masks = cohorts(d)
    masks["control"] = np.array(controls)
    return d, masks, pred


def measures(d, m, p, cutoff=None):
    require(np.isfinite(p).all(), "Score")
    y = d["y"]
    ok = d["eligible"]
    pos = ok & (y == 1)
    ctrl = m["control"]
    role = ctrl | pos
    benign = y == 0
    settlement = benign & m["settlement"]

    def stats(flag):
        return dict(
            counts(y[ok], flag[ok]),
            flags=int(flag.sum()),
            settlement=int((flag & settlement).sum()),
            control=int((flag & ctrl).sum()),
            other=int((flag & benign & ~settlement).sum()),
            family=[int((flag & pos & m[f]).sum()) for f in ("relay", "cycle", "distribution")],
        )

    curve = {}
    for r in [25, 45, 65, 85]:
        hit, t = prefix(p, pos, int(np.ceil(pos.sum() * r / 100)))
        curve[str(r)] = stats(hit)
        if r == 45 and cutoff is None:
            cutoff = t
    flag = np.zeros(len(p), bool)
    flag[np.argsort(-p, kind="stable")[: round(1802 * len(p) / 45099)]] = True
    rec = dict(
        ap=average_precision_score(y[ok], p[ok]),
        roles=roc_auc_score(y[role], p[role]),
        broad=roc_auc_score(y[pos | settlement], p[pos | settlement]),
        threshold=cutoff,
        policy=stats(p >= cutoff),
        yield_curve=curve,
        budget=stats(flag),
    )
    if len(y) == 45099:
        for k in [429, 849]:
            rec[str(k)] = stats(prefix(p, pos, k)[0])
        rec["world_auc"] = [
            roc_auc_score(y[role & (d["world"] == i)], p[role & (d["world"] == i)]) for i in VAL
        ]
    return rec


def select(train):
    ref = train["motif"]
    valid = [
        k
        for k, r in train.items()
        if r["ap"] >= ref["ap"] * 0.95
        and r["yield_curve"]["45"]["fp"] <= ref["yield_curve"]["45"]["fp"] * 1.05
    ]
    return min(
        valid, key=lambda k: (train[k]["yield_curve"]["45"]["settlement"], -train[k]["roles"])
    )


def intervals(d, m, pred, selected, *, baseline="motif", models=None):
    y = d["y"]
    w = d["world"]
    b = d["eligible"]
    c = m["control"] | (b & (y == 1))
    draws = np.vstack(
        [
            np.ones(12, int),
            np.random.default_rng(SEED).multinomial(12, np.full(12, 1 / 12), 1000),
        ]
    )
    pairs = {}
    for name in dict.fromkeys(
        models or ["motif", selected, "context", "moderate", "hard", "weighted_graph", "recent"]
    ):
        p = pred[name]
        ap = pooled(y[b], p[b], w[b], draws, True)
        roc = pooled(y[c], p[c], w[c], draws, False)
        idx = np.argsort(-p, kind="stable")
        pos = (b & (y == 1))[idx]
        neg = (y == 0)[idx]
        sett = (m["settlement"] & (y == 0))[idx]
        order = w[idx] - 37
        costs = []
        for draw in draws:
            weights = draw[order]
            tp = np.cumsum(weights * pos)
            j = np.searchsorted(tp, np.ceil(0.45 * tp[-1])) + 1
            costs.append([np.sum(weights[:j] * a[:j]) for a in (neg, sett)])
        pairs[name] = np.column_stack([ap, roc, costs])
    return {
        k: np.percentile((a - pairs[baseline])[1:], [2.5, 97.5], axis=0).T
        for k, a in pairs.items()
    }


def run():
    d, m, s = inputs(True)
    train = {k: measures(d, m, p) for k, p in s.items()}
    selected = select(train)
    save(
        PRIVATE / "policy.json",
        dict(selected=selected, thresholds={k: r["threshold"] for k, r in train.items()}),
    )
    print("OOF selection", selected, flush=True)
    d, m, s = inputs(False)
    val = {k: measures(d, m, p, train[k]["threshold"]) for k, p in s.items()}
    reference = read(REPORT / "accounts.json")
    for k, target in [("motif", "motif"), ("phase2", "extended_xgb_alt"), ("recent", "recent")]:
        for metric in ("ap", "roles"):
            require(abs(val[k][metric] - reference[target][metric]) < 1e-7, "Reference drift")
    np.savez(PRIVATE / "account-ranking.npz", ids=d["account"], **s)
    save(OUT / "accounts.json", dict(train=train, validation=val, selected=selected))
    save(OUT / "intervals.json", intervals(d, m, s, selected))


if __name__ == "__main__":
    run()
