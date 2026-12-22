"""Candidate-level discrimination and matched review counts."""

from collections import defaultdict

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from analysis.phase2.inputs import collect
from analysis.phase2.rings import judge, summarize
from analysis.phase3.candidates import restore
from analysis.phase3.common import ROOT, SEED, SOURCE, TRAIN, VAL, allowed, read, require, save
from analysis.phase3.heads import proposal_rows
from analysis.phase3.settlement_graph import OUT, PRIVATE


def compare(training, extension=None, comparator="group_reference"):
    d, _ = collect("train" if training else "validation")
    split = "oof" if training else "validation"
    worlds = TRAIN if training else VAL
    acc = {}
    if not training:
        with np.load(PRIVATE / "account-ranking.npz") as z:
            np.testing.assert_array_equal(z["ids"], d["account"])
            acc = {k: z[k] for k in z.files if k != "ids"}
        with np.load(PRIVATE / "stress.npz") as z:
            acc["no_device"] = z["no_device"]
    with np.load(PRIVATE / f"group-{split}.npz") as z:
        group = {"group_" + k: z[k] for k in z.files if k not in ("keys", "world")}
        w = z["world"]
        keys = z["keys"]
    if not training:
        with np.load(ROOT / "group_scores.npz") as z:
            np.testing.assert_array_equal(z["keys"], keys)
            np.testing.assert_allclose(group["group_reference"], z["candidate_xgb"])
            group["group_temporal"] = z["temporal"]
    if extension is not None:
        with np.load(extension / f"group-{split}.npz") as z:
            np.testing.assert_array_equal(z["keys"], keys)
            np.testing.assert_array_equal(z["world"], w)
            group.update({"new_" + k: z[k] for k in z.files if k not in ("keys", "world")})
        if not training:
            with np.load(extension / "scores.npz") as z:
                np.testing.assert_array_equal(z["ids"], d["account"])
                acc.update({"acct_" + k: z[k] for k in z.files if k != "ids"})
    require(not set(acc) & set(group), "Ranking name collision")
    states = []
    tables = defaultdict(list)
    for i in worlds:
        rows = proposal_rows(i)
        np.testing.assert_array_equal(keys[w == i], [r["key"] for r in rows])
        labels = read(ROOT / "labels" / f"{i}.json")
        states.extend(labels[r["key"]] for r in rows)
        props = [restore(r) for r in rows]
        t = read(SOURCE / "truth" / allowed(i))
        ids = d["account"][d["world"] == i]
        benign = set(ids[d["y"][d["world"] == i] == 0])
        cohort = t["benign_cohorts"]
        settlement = benign & set(cohort["settlement"])
        hubs = benign & set().union(
            *(cohort[k] for k in ("merchant", "payment_processor", "subscription", "ecommerce"))
        )
        rankings = {k: p[w == i] for k, p in group.items()}
        for name, values in acc.items():
            s = dict(zip(ids, values[d["world"] == i], strict=True))
            rankings[name] = [
                sum(sorted([s[a] for a in p.core], reverse=True)[:2]) / 2 for p in props
            ]
        for name, values in rankings.items():
            priority = dict(zip(props, values, strict=True))
            order = sorted(props, key=lambda p, priority=priority: (-priority[p], p.trace))
            for k in (10, 25):
                r = judge(order[:k], t["episodes"], benign, hubs)
                r["settlement"] = len(set().union(*(p.core for p in order[:k])) & settlement)
                tables[f"{name}/{k}"].append(r)
    result = {k: summarize(rows) for k, rows in tables.items()}
    draws = np.random.default_rng(SEED).integers(len(worlds), size=(10000, len(worlds)))
    for k, rows in tables.items():
        reference = tables[comparator + "/" + k.split("/")[-1]]
        for key in ["hits", "innocent", "settlement"]:
            delta = np.array([r[key] - v[key] for r, v in zip(rows, reference, strict=True)])
            result[k][key + "_delta"] = [
                int(delta.sum()),
                *np.percentile(delta[draws].sum(1), [2.5, 97.5]),
            ]
    if extension is not None and not training:
        for budget in (10, 25):
            key = f"acct_profile_graph/{budget}"
            for ref in ["recent", "weighted_graph"]:
                base = tables[f"{ref}/{budget}"]
                for field in ["hits", "settlement", "innocent"]:
                    delta = np.array(
                        [x[field] - y[field] for x, y in zip(tables[key], base, strict=True)]
                    )
                    result[key][field + "_" + ref] = [
                        int(delta.sum()),
                        *np.percentile(delta[draws].sum(1), [2.5, 97.5]),
                    ]
    y = np.array(states) == "positive"
    a = np.array(states) != "ambiguous"
    c = y | (np.array(states) == "control")
    skill = {
        k: dict(ap=average_precision_score(y[a], p[a]), auc=roc_auc_score(y[c], p[c]))
        for k, p in group.items()
    }
    return dict(skill=skill, queue=result)


def select(data):
    q = data["queue"]

    def get(k, field):
        return sum(q[f"{k}/{n}"][field] for n in [10, 25])

    valid = [
        k
        for k in data["skill"]
        if all(
            q[f"{k}/{n}"]["hits"] >= 0.97 * q[f"group_reference/{n}"]["hits"] for n in (10, 25)
        )
    ]
    return min(valid, key=lambda k: (get(k, "settlement"), -get(k, "hits")))


if __name__ == "__main__":
    tr = compare(True)
    selected = select(tr)
    print("OOF group selection", selected, flush=True)
    va = compare(False)
    require(va["queue"]["group_reference/25"]["hits"] == 85, "Queue drift")
    save(OUT / "groups.json", dict(train=tr, validation=va, selected=selected))
