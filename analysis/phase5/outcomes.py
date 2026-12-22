"""One-way outcome join and aggregate-only reporting."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import precision_recall_curve, roc_auc_score

from analysis.phase1.audit import labels
from analysis.phase1.loader import checked
from analysis.phase2.metrics import counts, curve, reliability, skill, top
from analysis.phase2.rings import judge, match
from analysis.phase3.audit import pair
from analysis.phase3.candidates import restore
from analysis.phase3.settlement_eval import prefix
from analysis.phase3.uncertainty import pooled
from analysis.phase5.freeze import (
    OUT,
    PRIOR,
    REPO,
    SOURCE,
    D,
    P,
    digest,
    inventory,
    lock,
    read,
    require,
    save,
    stamp,
)
from analysis.phase5.inference import key


def authorize():
    f, s, v = [read(D / (k + ".json")) for k in ["freeze", "sealed", "verified"]]
    require(
        inventory() == f["files"] and f["validation"] == digest(D / "validation.json"), "freeze"
    )
    require(
        digest(D / "freeze.json") == v["freeze"] == s["freeze"]
        and digest(D / "sealed.json") == v["seal"],
        "seal",
    )
    require(
        s["files"]
        == v["files"]
        == {f"{i}.json": digest(D / f"{i}.json") for i in range(49, 67)},
        "replay",
    )
    dev = read(OUT / "validation.json")
    require(
        dev["script"] == digest(Path(__file__))
        and dev["accounts"]["device_free"]["global"]["tp"] == 580
        and dev["groups"]["direct_candidate"]["25"]["hits"] == 89
        and dev["groups"]["profile"]["25"]["hits"] == 90,
        "development",
    )
    lock(
        D / "unsealed.json",
        dict(time=stamp(), script=dev["script"], verified=digest(D / "verified.json")),
    )
    for i in range(49, 67):
        lock(D / f"outcome-{i}.json", read(checked(SOURCE, "truth/" + key(i))))
    lock(D / "joined.json", {str(i): digest(D / f"outcome-{i}.json") for i in range(49, 67)})


def one(i):
    d = read(D / f"{i}.json")
    if i < 49:
        t = read(checked(SOURCE, "truth/" + key(i)))
    else:
        path = D / f"outcome-{i}.json"
        require(
            read(D / "joined.json")[str(i)] == digest(path)
            and digest(D / f"{i}.json") == read(D / "sealed.json")["files"][f"{i}.json"],
            "input",
        )
        t = read(path)
    a = np.array(d["active"])
    ids = np.array(d["accounts"])
    y, stats = labels(ids, a, t["episodes"])
    c, _ = labels(ids, a, t["controls"])
    ctrl = (c["eligible"] & c["core"])[a]
    ids = ids[a]
    core = y["core"][a]
    ok = y["eligible"][a]
    groups = {k: np.isin(ids, v) for k, v in t["benign_cohorts"].items()}
    groups["control"] = ctrl
    for fam in ["cycle", "relay", "distribution"]:
        groups[fam] = np.isin(
            ids, [x for e in t["episodes"] if e["family"] == fam for x in e["core"]]
        )
    require(not (core & ctrl).any(), "collision")
    benign = set(ids[~core])
    hubs = (
        set(
            ids[
                groups["merchant"]
                | groups["payment_processor"]
                | groups["ecommerce"]
                | groups["subscription"]
            ]
        )
        & benign
    )
    rows = list(map(restore, d["rows"]))
    strict = [p for p in rows if len(p.core) >= 2]
    truth = t["episodes"]
    q = {
        "structural": {"all": judge(rows, truth, benign, hubs, True)},
        "strict": {"all": judge(strict, truth, benign, hubs)},
    }
    hits = {}
    for k, ix in d["queues"].items():
        if k.endswith(("_iso", "_platt")):
            continue
        q[k] = {}
        for b in [5, 10, 25, 50]:
            picks = [rows[j] for j in ix[:b]]
            r = judge(picks, truth, benign, hubs, k.startswith("hub_"))
            actors = {x for p in picks for x in p.core}
            r["settlement"] = len(actors & benign & set(t["benign_cohorts"]["settlement"]))
            r["context_only"] = len({x for p in picks for x in p.members} - actors)
            if b == 25:
                hits[k] = set(match(picks, truth, k.startswith("hub_")))
                r["matched_controls"] = len(match(picks, t["controls"], k.startswith("hub_")))
            q[k][str(b)] = r
    overlap = {k: len(v & hits["direct_candidate"]) for k, v in hits.items()}
    assigned = {p.trace for p in match(strict, truth, False).values()}
    gtarget = [p.trace in assigned for p in strict]
    x = np.expm1(d["x"])
    return dict(
        y=core,
        ok=ok,
        world=np.full(len(ids), i),
        scores=d["individual"],
        direct=d["direct"],
        gtarget=gtarget,
        groups=groups,
        q=q,
        stats=stats,
        overlap=overlap,
        inc=np.rint(x[:, 0]),
        sent=np.rint(x[:, 1] + x[:, 2]),
        payments=d["payments"],
        links=d["links"],
    )


def ci(x):
    return [x[0], *np.percentile(x[1:], [2.5, 97.5])]


def cal(y, p):
    r = reliability(y, p)
    r["ece"] = sum(abs(a - b) * n for a, b, n in r["bins"]) / len(y)
    return r


def report(tag, start, n):
    ds = [one(i) for i in range(start, start + n)]

    def cat(k):
        return np.concatenate([d[k] for d in ds])

    def merge(k):
        return {j: np.concatenate([d[k][j] for d in ds]) for j in ds[0][k]}

    w, y, ok = map(cat, ["world", "y", "ok"])
    g = merge("groups")
    pos = y & ok
    role = pos | g["control"]
    draws = np.vstack(
        [np.ones(n, int), np.random.default_rng(3089).multinomial(n, np.full(n, 1 / n), 1000)]
    )
    cells = defaultdict(list)
    for j, z in enumerate(zip(w, cat("inc"), cat("sent"), strict=True)):
        if role[j]:
            cells[z].append(j)
    pairs = [
        (j[pos[j]], j[g["control"][j]]) for ix in cells.values() if len(j := np.array(ix)) > 1
    ]
    cuts = read(P / "cuts.json")
    cuts["device_free"] = {
        str(i): v
        for i, v in enumerate(
            read(PRIOR / "stress_policy.json")["thresholds"]["no_device"].values(), 1
        )
    }
    old = read(REPO / "reports/phase3/accounts.json")
    for k in ["local", "extended", "recent"]:
        cuts[k] = {"historical": old[k if k == "recent" else k + "_xgb_alt"]["threshold"]}

    def workload(m):
        return dict(
            **counts(y[ok], m[ok]),
            flagged=m.sum(),
            full=counts(y, m),
            fp1000=1000 * (m & ~y).mean(),
            cohorts={
                k: [(v & m & ok).sum(), (v & ok).sum(), (m & v & ~y).sum()]
                for k, v in g.items()
            },
        )

    acc = {}
    boot = {}
    for k, p in merge("scores").items():
        r = acc[k] = dict(
            **skill(y[ok], p[ok]),
            matched=roc_auc_score(y[role], p[role]),
            full=skill(y, p),
            quantiles=np.quantile(p, [0.05, 0.5, 0.95, 0.99]),
        )
        if np.min(p) >= 0 and np.max(p) <= 1:
            r["calibration"] = cal(y[ok], p[ok])
        if k.endswith(("_iso", "_platt")):
            continue
        num, den = np.sum([pair(p[a], p[b]) for a, b in pairs], axis=0)
        r.update(
            activity=num / den,
            pairs=den,
            budgets={str(b): workload(top(p, w, b)) for b in [10, 25, 50, 100, 150]},
            policies={j: dict(cut=t, **workload(p >= t)) for j, t in cuts.get(k, {}).items()},
            yieldFP=[
                workload(prefix(p, pos, int(np.ceil(pos.sum() * rate)))[0])["fp"]
                for rate in [0.45, 849 / 961]
            ],
        )
        r["global"] = workload(top(p, w * 0, round(1802 * n / 12)))
        pr, rc, _ = precision_recall_curve(y[ok], p[ok])
        r["curve"] = curve(rc, pr)
        r["worlds"] = [
            skill(y[m], p[m])["ap"] for i in np.unique(w) if (m := ok & (w == i)).any()
        ]
        if k in ["device_free", "weighted", "logistic", "profile", "extended"]:
            boot[k] = [
                pooled(y[m].astype(int), p[m], w[m] - start + 37, draws, ap)
                for m, ap in [(ok, True), (role, False)]
            ]
    for k, v in boot.items():
        acc[k]["ci"] = [ci(z) for z in v]
        acc[k]["delta"] = [ci(z - b) for z, b in zip(v, boot["device_free"], strict=True)]
    groups = {}
    for k, levels in ds[0]["q"].items():
        groups[k] = {}
        for b in levels:
            items = [d["q"][k][b] for d in ds]
            r = groups[k][b] = dict(sum(items, Counter()))
            for j in items[0]:
                r.setdefault(j, 0)
            r["precision"] = r["hits"] / max(1, r["alerts"])
            r["recall"] = r["hits"] / r["truth"]
            if b == "25":
                r["shared"] = sum(d["overlap"][k] for d in ds)
                r["worlds"] = [j["hits"] for j in items]
                for field in ["hits", "innocent"]:
                    v = np.array([j[field] for j in items])
                    ref = np.array([d["q"]["direct_candidate"][b][field] for d in ds])
                    r[field + "_ci"] = ci(draws @ v)
                    r[field + "_delta"] = ci(draws @ (v - ref))
    gt = cat("gtarget")
    direct = {
        k: dict(**skill(gt, p), **(cal(gt, p) if p.min() >= 0 and p.max() <= 1 else {}))
        for k, p in merge("direct").items()
    }
    worlds = [
        dict(
            world=d["world"][0],
            active=len(d["y"]),
            payments=d["payments"],
            links=d["links"],
            received=d["inc"].mean(),
            sent=d["sent"].mean(),
            **d["stats"],
        )
        for d in ds
    ]
    save(
        OUT / (tag + ".json"),
        dict(
            script=digest(Path(__file__)),
            worlds=worlds,
            accounts=acc,
            groups=groups,
            direct=direct,
            negative=counts(y[ok], np.zeros(ok.sum(), bool)),
        ),
    )


if __name__ == "__main__":
    if sys.argv[1] == "dev":
        report("validation", 37, 12)
    else:
        if sys.argv[1] == "open":
            authorize()
        report("test", 49, 12)
        report("shift", 61, 6)
