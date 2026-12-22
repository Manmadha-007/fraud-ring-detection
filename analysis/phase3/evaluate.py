"""Account evaluation and per-world queue replay. Training OOF thresholds only."""

from collections import Counter, defaultdict

import numpy as np
from scipy.special import logit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

from analysis.discovery.evaluate import match
from analysis.phase2 import metrics as met
from analysis.phase2.inputs import collect
from analysis.phase2.rings import judge, summarize
from analysis.phase3.candidates import restore
from analysis.phase3.common import (
    FOLDS,
    PRIVATE,
    REPORT,
    ROOT,
    SEED,
    SOURCE,
    TRAIN,
    VAL,
    allowed,
    graph,
    population,
    read,
    require,
    require_audit,
    save,
)
from analysis.phase3.heads import proposal_rows
from analysis.phase3.sage import MODES

XGB = "extended_xgb_alt"
BUDGETS = (5, 10, 15, 20, 25, 50)


def scores(d, train):
    base = met.predictions(d, "oof" if train else "validation")
    out = {k: base[k] for k in [XGB, "extended_rf_base", "extended_lr_alt", "local_xgb_alt"]}
    nn = defaultdict(list)
    controls = []
    for i in TRAIN if train else VAL:
        active = graph(i)["active"]
        t = population(i)
        mask = d["world"] == i
        np.testing.assert_array_equal(d["eligible"][mask], t["eligible"][active])
        np.testing.assert_array_equal(d["y"][mask], t["core"][active])
        controls.extend(t["control"][active])
        for mode in MODES:
            arr = []
            for j, held in enumerate(FOLDS):
                if train and i not in held:
                    continue
                with np.load(ROOT / "scores" / mode / f"{j}-{i}.npz") as z:
                    arr.append(z["p"][active])
            require(len(arr) == (1 if train else 6), "OOF count")
            nn[mode].extend(np.mean(arr, axis=0, dtype=float))
    out.update({k: np.array(s) for k, s in nn.items()})
    with np.load(ROOT / "account.npz") as data:
        np.testing.assert_array_equal(data["world" if train else "validation"], d["world"])
        if not train:
            np.testing.assert_array_equal(data["keys"], d["account"])
        out["motif"] = data["oof" if train else "p"]
    return out, np.asarray(controls)


def accounts():
    tr, _ = collect("train")
    va, _ = collect("validation")
    prior, _ = scores(tr, True)
    pred, ctrl = scores(va, False)
    a, b = tr["eligible"], va["eligible"]
    y = va["y"]
    c = ctrl | (b & (y == 1))
    groups = met.cohorts(va)
    out = {}

    def design(p):
        return logit(p.astype(float).clip(1e-6, 1 - 1e-6))[:, None]

    for name, s in pred.items():
        oof = prior[name][a]
        require(np.isfinite(s).all() and np.isfinite(oof).all(), "Score")
        threshold = met.operating(tr["y"][a], oof)["F1"]
        r = met.summarize(va, s, groups, threshold)
        cal = LogisticRegression().fit(design(oof), tr["y"][a])
        calibrated = cal.predict_proba(design(s[b]))[:, 1]
        rank = np.argsort(-s, kind="stable")[:1802]
        roc = roc_curve(y[b], s[b])
        pr = precision_recall_curve(y[b], s[b])
        r.update(
            roles=roc_auc_score(y[c], s[c]),
            raw=met.reliability(y[b], s[b]),
            cal=met.reliability(y[b], calibrated),
            coef=[cal.intercept_[0], cal.coef_[0, 0]],
            matched_cycle=int((b & groups["cycle"])[rank].sum()),
            matched_fp=int((1 - y[rank]).sum()),
            oof=average_precision_score(tr["y"][a], oof),
            roc_curve=met.curve(*roc[:2]),
            pr_curve=met.curve(pr[1], pr[0]),
        )
        world = []
        for i in VAL:
            idx = va["world"] == i
            world.append(
                [
                    average_precision_score(y[idx & b], s[idx & b]),
                    roc_auc_score(y[idx & c], s[idx & c]),
                ]
            )
        r["world"] = world
        out[name] = r
    require(abs(out[XGB]["ap"] - 0.2331) < 0.0001, "Reference AP")
    save(REPORT / "accounts.json", out)
    np.savez(ROOT / "validation.npz", account=va["account"], **pred)
    return va, pred


def queues(d, scores):
    detail = defaultdict(list)
    hubq = defaultdict(Counter)
    old = read(PRIVATE / "ring_worlds.json")
    group = {}
    keys = [r["key"] for i in VAL for r in proposal_rows(i)]
    for path in ("group_scores", "candidate", "workload"):
        with np.load(ROOT / (path + ".npz")) as z:
            np.testing.assert_array_equal(keys, z["keys"])
            if path == "candidate":
                group["tuned"] = z["p"]
            else:
                group.update({k: z[k] for k in z.files if k != "keys"})
    offset = 0
    for i in VAL:
        t = read(SOURCE / "truth" / allowed(i))
        truth = t["episodes"]
        idx = d["world"] == i
        ids = d["account"][idx]
        benign = set(ids[d["y"][idx] == 0])
        hubs = benign.intersection(
            set().union(
                *(
                    t["benign_cohorts"][k]
                    for k in ("merchant", "payment_processor", "subscription", "ecommerce")
                )
            )
        )
        props = [restore(r) for r in proposal_rows(i)]
        single = [restore(r) for r in proposal_rows(i, True)]
        detail["structural"].append(judge(props + single, truth, benign, hubs, True))
        detail["strict"].append(judge(props, truth, benign, hubs))
        valid = {p for p in props if match([p], truth, False)}
        ranks = {"order": props}

        def order(p, props=props):
            return sorted(props, key=lambda item: (-p[item], item.trace))

        for name, s in scores.items():
            lookup = dict(zip(ids, s[idx], strict=True))
            core = {p: sorted([lookup[a] for a in p.core], reverse=True) for p in props}
            ranks[name] = order({p: sum(v[:2]) / 2 for p, v in core.items()})
            if name in ("directed", XGB, "long"):
                ranks[name + "_mean"] = order({p: np.mean(v) for p, v in core.items()})
                ranks[name + "_max"] = order({p: v[0] for p, v in core.items()})
            queue = sorted(single, key=lambda p: (-lookup[p.hub], p.trace))
            unique = {}
            for p in queue:
                unique.setdefault(p.hub, p)
            for k in (10, 25):
                chosen = list(unique.values())[:k]
                targets = [e for e in truth if e["family"] == "distribution"]
                hubq[f"{name}/{k}"].update(judge(chosen, targets, benign, hubs, True))
        for name, pred in group.items():
            ranks[name] = order(
                dict(zip(props, pred[offset : offset + len(props)], strict=True))
            )
        offset += len(props)
        for name, rows in ranks.items():
            for k in BUDGETS:
                chosen = rows[:k]
                r = judge(chosen, truth, benign, hubs)
                r["duplicates"] = sum(p in valid for p in chosen) - r["hits"]
                r["settlement"] = len(
                    set().union(*(p.core for p in chosen))
                    & benign
                    & set(t["benign_cohorts"]["settlement"])
                )
                key = f"all/{name}/{k}"
                if key in old:
                    require(
                        all(r[j] == v for j, v in old[key][i - 37].items()),
                        "Phase 2 drift " + key,
                    )
                detail[key].append(r)
                if k in (10, 25):
                    detail[f"relay/{name}/{k}"].append(
                        judge(
                            [p for p in rows if p.family == "relay"][:k],
                            [e for e in truth if e["family"] == "relay"],
                            benign,
                            hubs,
                        )
                    )
    for k in (10, 25):
        detail[f"relay/formula/{k}"] = old[f"relay/formula/{k}"]
    result = {key: summarize(rows) for key, rows in detail.items()}
    draws = np.random.default_rng(SEED).integers(12, size=(10000, 12))
    for key, rows in detail.items():
        if key.startswith("all/"):
            for base in ("order", XGB):
                ref = detail[f"all/{base}/" + key.split("/")[-1]]
                for field in ("hits", "innocent"):
                    diff = np.array(
                        [r[field] - s[field] for r, s in zip(rows, ref, strict=True)]
                    )
                    result[key][field + "_" + base] = [
                        int(diff.sum()),
                        *np.percentile(diff[draws].sum(1), [2.5, 97.5]),
                    ]
    save(ROOT / "worlds.json", detail)
    save(
        REPORT / "queues.json",
        dict(
            results=result,
            hubs=hubq,
            ceiling={k: sum(min(k, r["hits"]) for r in detail["strict"]) for k in BUDGETS},
        ),
    )
    print(result["strict"], flush=True)


if __name__ == "__main__":
    require_audit()
    queues(*accounts())
