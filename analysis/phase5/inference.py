"""Trusted offline bundle and observation-only replay."""

import gzip
import json
from collections import Counter, defaultdict
from datetime import datetime

import joblib
import numpy as np

from analysis.phase1.graphs import construct
from analysis.phase1.loader import checked
from analysis.phase2.inputs import DATA, PRIVATE, REPO
from analysis.phase2.rings import comparator
from analysis.phase3.candidates import extract, restore
from analysis.phase3.common import (
    COLUMNS,
    ROOT,
    SOURCE,
    VIEWS,
    read,
    require,
)
from analysis.phase3.context_features import ledger, profile
from analysis.phase3.heads import score_head
from analysis.phase3.sage import infer, load
from analysis.phase3.settlement_features import features
from analysis.phase4.base import CT, PRIOR
from analysis.phase4.hybrid import aggregate, apply, pool
from analysis.phase4.replay import models

D = DATA / "phase5"
OUT = REPO / "reports/phase5"


def key(i):
    require(37 <= i <= 66, "evaluation only")
    return ("validation" if i <= 48 else "test" if i <= 60 else "shift") + f"/world-{i:03}.json"


def bundle_load():
    return (
        models(),
        joblib.load(PRIOR / "no_device.joblib"),
        joblib.load(PRIOR / "group-context.joblib"),
        {k: joblib.load(PRIVATE / f"{k}_xgb_alt.joblib") for k in ("local", "extended")},
        [
            load(
                PRIOR / f"models/recent/fold-{j}.npz",
                read(PRIOR / "manifest.json")["files"][f"models/recent/fold-{j}.npz"],
            )
            for j in range(6)
        ],
    )


def predict(bundle, snap, history):
    heads, schema, profile_names = bundle[0]
    g, trace = construct(snap)
    rows = extract(snap)["records"]
    strict = [r for r in rows if len(r["nodes"]) >= 2]
    require(strict, "No strict proposals for this research batch")
    events, ids = ledger(snap, history)
    a, names, _, _ = profile(events, ids, rows, 29)
    require(names[:21] == profile_names, "Profile order")
    x, cols, z, cols2 = features(g, trace["accounts"], rows)
    active = g["active"]
    x = x[active]
    accounts = np.array(trace["accounts"])[active]

    def select(x, cols, names):
        return x[:, [cols.index(k) for k in names]]

    parts = []
    groups = []
    graph = []
    for j, b in enumerate(heads):
        p = score_head(b["tree"], select(x, cols, schema["tree"]))
        u = score_head(b["reduced"], select(x, cols, schema["reduced"]))
        c = score_head(b["candidate"], select(z, cols2, schema["candidate"]))
        h = infer(b[CT.name], g, COLUMNS, a[:, :21].astype("f"))[0][active]
        t = infer(b[ROOT.name], g, COLUMNS)[0][active]
        graph.append(
            dict(profile=h, recent=t, weighted_graph=infer(bundle[4][j], g, COLUMNS)[0][active])
        )
        score = np.column_stack([p, h, t, u]).astype(float)
        extra = select(
            x,
            cols,
            [
                "day_received_count",
                "day_sent_count",
                "relay_count",
                "cycle_count",
                "distribution_count",
            ],
        )
        parts.append(apply(dict(x=score, extra=extra, w=np.zeros(len(p))), b["account"]))
        group = np.column_stack([c, pool(score, accounts, strict)])
        extra = select(z, cols2, ["structure_cycle", "structure_size", "temporal_span"])
        groups.append(apply(dict(x=group, extra=extra, w=np.zeros(len(c))), b["group"]))
    individual = aggregate(parts)
    direct = aggregate(groups)

    individual.update(aggregate(graph))
    individual["device_free"] = score_head(
        bundle[1], select(x, cols, read(PRIOR / "stress_policy.json")["no_device"])
    )
    direct["candidate"] = score_head(
        bundle[2], select(z, cols2, read(PRIOR / "spec.json")["group"]["context"]["columns"])
    )
    for k, model in bundle[3].items():
        individual[k] = model.predict_proba(select(g["x"][active], COLUMNS, VIEWS[k]))[:, 1]
    devices = defaultdict(Counter)
    past = [set() for _ in range(4)]
    for r in snap["associations"]:
        if r["kind"] == "device":
            ref = devices[r["provider"], r["reference"]]
            ref[r["account"]] = max(ref[r["account"]], r["quality"])
    cut = datetime.fromisoformat(snap["cutoff"])
    for e in snap["payments"]:
        day = (cut - datetime.fromisoformat(e["occurred_at"])).days
        if 1 <= day <= 4:
            past[day - 1].add((e["sender"], e["receiver"]))
    queues = {}
    props = list(map(restore, rows))
    idx = [j for j, r in enumerate(rows) if len(r["nodes"]) >= 2]

    def order(k, ix, v):
        require(len(ix) == len(v) and np.isfinite(v).all(), k)
        queues[k] = [
            j
            for j, s in sorted(
                zip(ix, v, strict=True), key=lambda t: (-float(t[1]), props[t[0]].trace)
            )
        ]

    relay = [j for j in idx if props[j].family == "relay"]
    expert = [comparator(props[j], devices, past) for j in relay]
    order("expert", relay, expert)
    for k, v in direct.items():
        order("direct_" + k, idx, v)
    singles = [j for j, p in enumerate(props) if len(p.core) == 1]
    for k, v in individual.items():
        require(len(v) == len(accounts) and np.isfinite(v).all(), k)
        if "_" in k and k not in ("device_free", "weighted_graph"):
            continue
        order(k, idx, pool(v[:, None], accounts, strict).ravel())
        lookup = dict(zip(accounts, v, strict=True))
        order("hub_" + k, singles, [lookup[next(iter(props[j].core))] for j in singles])
        seen = set()
        queues["hub_" + k] = [
            j
            for j in queues["hub_" + k]
            if props[j].core not in seen and not seen.add(props[j].core)
        ]
    return dict(
        rows=rows,
        accounts=trace["accounts"],
        active=active,
        individual=individual,
        direct=direct,
        queues=queues,
        expert=expert,
        x=g["x"][active, :3],
        payments=len(snap["payments"]),
        links=len(snap["associations"]),
    )


def replay(b, i):
    k = key(i)
    snap = read(checked(SOURCE, "observed/" + k))
    with gzip.open(checked(SOURCE, "history/" + k + ".gz")) as f:
        history = json.load(f)
    return predict(b, snap, history)
