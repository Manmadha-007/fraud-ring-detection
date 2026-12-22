"""Budget replay, calibration and cluster uncertainty on validation only."""

from collections import defaultdict

import numpy as np
from scipy.stats import rankdata
from sklearn.metrics import log_loss, precision_recall_curve, roc_auc_score, roc_curve

from analysis.discovery.evaluate import match
from analysis.phase2.metrics import curve, operating, predictions, reliability, skill, top
from analysis.phase2.rings import judge, summarize
from analysis.phase3.audit import pair
from analysis.phase3.candidates import restore
from analysis.phase3.common import SEED, SOURCE, VAL, allowed, read, require, save
from analysis.phase3.context_eval import get
from analysis.phase3.heads import proposal_rows
from analysis.phase3.settlement_eval import intervals, measures
from analysis.phase3.settlement_stress import policy, threshold
from analysis.phase4.base import PRIOR, P, R
from analysis.phase4.hybrid import arrays, pool


def inner(task):
    data = arrays(P / f"{task}-train.npz")
    rows = [arrays(P / f"inner-{task}{j}.npz") for j in range(6)]
    return data, {k: np.concatenate([v[k] for v in rows]) for k in rows[0]}


def calibration(y, p):
    r = reliability(y, p)
    return dict(
        r,
        loss=log_loss(y, p, labels=[0, 1]),
        ece=sum(abs(a - b) * n for a, b, n in r["bins"]) / len(y),
    )


def ranks(scores):
    return {
        k: p
        for k, p in scores.items()
        if "_" not in k
        or k
        in (
            "logistic_platt",
            "logistic_iso",
            "trees_platt",
            "trees_iso",
            "profile_graph",
            "no_device",
            "weighted_graph",
        )
    }


def accounts():
    tr, s = inner("account")
    y = tr["y"]
    ok = tr["a"]
    cuts = {}
    for k, p in s.items():
        cuts[k] = operating(y[ok], p[ok]) | {
            str(i): threshold(p, y == 0, i / 100) for i in (1, 2, 3)
        }
    save(P / "cuts.json", cuts)
    d, m, prior = get(False)
    np.testing.assert_array_equal(d["account"], arrays(P / "account-val.npz")["ids"])
    pred = arrays(P / "pred-account.npz")
    base = {
        k: prior[k]
        for k in [
            "no_device",
            "profile_graph",
            "recent",
            "limited",
            "weighted_graph",
            "history",
        ]
    }
    base["phase2"] = predictions(d, "validation")["extended_xgb_alt"]
    y = d["y"]
    ok = d["eligible"]
    result = {}
    counts = np.rint(np.expm1(d["x"][:, :3])).astype(int)
    code = d["world"] * 10000000 + counts[:, 0] * 10000 + counts[:, 1] + counts[:, 2]
    pos = ok & (y == 1)
    ctrl = m["control"]
    groups = [np.flatnonzero((code == i) & (pos | ctrl)) for i in np.unique(code[pos | ctrl])]
    for k, p in (base | pred).items():
        r = skill(y[ok], p[ok])
        r["calibration"] = calibration(y[ok], p[ok])
        if k in ranks(pred) or k in base:
            r.update(measures(d, m, p, 0.5))
            del r["policy"], r["threshold"]
            r["local"] = policy(d, m, top(p, d["world"], 150))
            if k in cuts:
                r["operating"] = {key: policy(d, m, p >= cut) for key, cut in cuts[k].items()}
            total = sum((pair(p[g[pos[g]]], p[g[ctrl[g]]]) for g in groups), np.zeros(2))
            r["activity"] = total[0] / total[1]
            r["roc_curve"] = curve(*roc_curve(y[ok], p[ok])[:2])
            prec, rec, _ = precision_recall_curve(y[ok], p[ok])
            r["pr_curve"] = curve(rec, prec)
        r["cohort"] = {}
        for name in ("relay", "cycle", "distribution"):
            mask = (m[name] & ok) | ctrl
            r["cohort"][name] = calibration(y[mask], p[mask])
        for name in ("settlement", "merchant", "ordinary", "household", "payroll"):
            mask = m[name] & (y == 0)
            r["cohort"][name] = dict(
                mean=p[mask].mean(), fp=int((top(p, d["world"], 150) & mask).sum())
            )
        result[k] = r
    require(
        result["no_device"]["budget"]["tp"] == 580 and result["phase2"]["budget"]["tp"] == 429,
        "Reference",
    )
    save(R / "accounts.json", result)
    scores = base | ranks(pred)
    names = [*list(base), "logistic", "trees"]
    mat = np.column_stack([scores[k] for k in names])
    flags = np.column_stack([top(p, d["world"], 150) for p in mat.T]).astype(int)
    overlap = {}
    for key, mask in [("tp", pos), ("fp", y == 0), ("settlement", m["settlement"] & (y == 0))]:
        z = flags[mask]
        overlap[key] = z.T @ z
    save(
        R / "overlap.json",
        dict(
            names=names,
            pearson=np.corrcoef(mat.T),
            spearman=np.corrcoef(rankdata(mat, axis=0).T),
            overlap=overlap,
        ),
    )
    return d, m, scores


def queues(d, scores):
    group = arrays(P / "group-val.npz")
    g = ranks(arrays(P / "pred-group.npz"))
    with np.load(PRIOR / "group-validation.npz") as z:
        np.testing.assert_array_equal(z["keys"], group["ids"])
        g.update(candidate=z["context"], reduced=z["limited"])
    a = group["a"]
    y = group["y"]
    c = (y == 1) | group["ctrl"]
    save(
        R / "candidates.json",
        {
            k: dict(
                **skill(y[a], p[a]),
                controls=roc_auc_score(y[c], p[c]),
                cal=calibration(y[a], p[a]),
            )
            for k, p in g.items()
        },
    )
    rows = defaultdict(list)
    separate = defaultdict(list)
    for i in VAL:
        t = read(SOURCE / "truth" / allowed(i))
        mask = d["world"] == i
        ids = d["account"][mask]
        benign = set(ids[d["y"][mask] == 0])
        cohort = t["benign_cohorts"]
        hubs = benign & set().union(
            *(cohort[k] for k in ("merchant", "payment_processor", "subscription", "ecommerce"))
        )
        raw = proposal_rows(i)
        idx = group["w"] == i
        np.testing.assert_array_equal(group["ids"][idx], [r["key"] for r in raw])
        props = [restore(r) for r in raw]
        single = [restore(r) for r in proposal_rows(i, True)]
        truth = t["episodes"]
        valid = {p for p in props if match([p], truth, False)}
        orders = {"order": -np.arange(len(props))}
        for k, p in scores.items():
            orders[k] = pool(p[mask, None], ids, raw).ravel()
            lookup = dict(zip(ids, p[mask], strict=True))
            h = {}
            for prop in sorted(
                single, key=lambda row, lookup=lookup: (-lookup[row.hub], row.trace)
            ):
                h.setdefault(prop.hub, prop)
            for n in [10, 25]:
                separate[f"{k}/{n}"].append(
                    judge(
                        list(h.values())[:n],
                        [e for e in truth if e["family"] == "distribution"],
                        benign,
                        hubs,
                        True,
                    )
                )
        orders.update({"group_" + k: p[idx] for k, p in g.items()})
        for k, s in orders.items():
            look = dict(zip(props, s, strict=True))
            order = sorted(props, key=lambda row, look=look: (-look[row], row.trace))
            for n in [5, 10, 15, 20, 25, 50]:
                chosen = order[:n]
                r = judge(chosen, truth, benign, hubs)
                r["duplicates"] = sum(p in valid for p in chosen) - r["hits"]
                r["settlement"] = len(
                    set().union(*(p.core for p in chosen)) & benign & set(cohort["settlement"])
                )
                rows[f"{k}/{n}"].append(r)
    out = {k: summarize(v) for k, v in rows.items()}
    require(
        out["group_candidate/25"]["hits"] == 89 and out["profile_graph/25"]["hits"] == 90,
        "Group drift",
    )
    draws = np.random.default_rng(SEED).integers(12, size=(10000, 12))
    for key, v in rows.items():
        for ref in ("group_candidate", "profile_graph"):
            other = rows[ref + "/" + key.split("/")[-1]]
            for field in ("hits", "innocent"):
                diff = np.array([x[field] - y[field] for x, y in zip(v, other, strict=True)])
                out[key][field + "_" + ref] = [
                    diff.sum(),
                    *np.percentile(diff[draws].sum(1), [2.5, 97.5]),
                ]
    save(P / "worlds.json", rows)
    save(R / "queues.json", dict(all=out, hubs={k: summarize(v) for k, v in separate.items()}))


if __name__ == "__main__":
    data, masks, values = accounts()
    queues(data, values)
    save(
        R / "intervals.json",
        intervals(
            data,
            masks,
            values,
            "logistic",
            baseline="no_device",
            models=[
                "no_device",
                "logistic",
                "trees",
                "fusion",
                "cost",
                "weighted",
                "equal",
                "strong",
                "rank",
            ],
        ),
    )
