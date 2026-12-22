"""Observed-only settlement features. No IDs or private inputs."""

from collections import Counter, defaultdict

import numpy as np

from analysis.phase3.common import COLUMNS, VIEWS, require
from analysis.phase3.heads import group_matrix
from analysis.phase3.optimize import project


def features(g, ids, rows):
    idx = {a: i for i, a in enumerate(ids)}
    n = len(ids)
    require(n == len(g["x"]) == len(idx), "Node schema")
    partners = defaultdict(set)
    days = defaultdict(set)
    values = defaultdict(list)
    for (u, v), age, amount in zip(
        g["edge_index"].T, g["edge_age"], g["edge_paise"], strict=True
    ):
        if age >= 1440:
            days[u, v].add(age // 1440)
            values[u, v].append(amount)
            partners[u].add(v)
            partners[v].add(u)
    relations = {}
    for kind in ["device", "beneficiary"]:
        by = defaultdict(dict)
        degree = defaultdict(set)
        for (u, r), q in zip(g[kind + "_index"].T, g[kind + "_quality"], strict=True):
            by[u][r] = max(by[u].get(r, 0), float(q))
            degree[r].add(u)
        relations[kind] = by, degree
    enriched = []
    specific = []
    for r in rows:
        require(sorted(idx[a] for a in r["core"]) == r["nodes"], "Core identity")
        hub = idx[r["hub"]]
        core = set(r["nodes"])
        actors = core | {hub}
        legs = [(idx[a], idx[b], value) for _, _, a, b, value in r["evidence"] if b]
        inside = [(u, v) for u, v, _ in legs if u in actors and v in actors]
        f = dict(
            hub_active=int(hub in core),
            prior_hub_partners=len(partners[hub]),
            prior_internal=sum(bool(days[k]) for k in inside) / max(1, len(inside)),
            prior_reverse=np.mean([bool(days[v, u]) for u, v, _ in legs]),
            prior_amount=np.mean(
                [
                    any(0.8 * x <= amount <= 1.2 * x for x in values[u, v])
                    for u, v, amount in legs
                ]
            ),
            prior_external=np.mean([len(partners[u] - actors) for u in sorted(actors)]),
            prior_stable=np.mean([len(days[u, v]) >= 2 for u, v, _ in legs]),
        )
        for kind, (by, degree) in relations.items():
            counts = Counter(k for u in actors for k in by[u])
            shared = [k for k, c in counts.items() if c >= 2]
            f[kind + "_pair"] = int(bool(shared))
            f[kind + "_hub"] = int(any(k in by[hub] for k in shared))
            f[kind + "_restricted"] = int(any(len(degree[k]) == counts[k] for k in shared))
            f[kind + "_quality"] = max(
                (
                    sorted([by[u].get(k, 0) for u in actors])[-2] / np.sqrt(len(degree[k]))
                    for k in shared
                ),
                default=0,
            )
            f[kind + "_coverage"] = sum(bool(by[u]) for u in actors) / len(actors)
        enriched.append(dict(r, features=r["features"] | f))
        specific.append(f)
    base = VIEWS["extended"]
    original = sorted(set(rows[0]["features"]) - {"financial_net"})
    added = sorted(specific[0])
    names = [*base, "relay_count", "cycle_count", "distribution_count", *original, *added]
    x = np.column_stack(
        [g["x"][:, [COLUMNS.index(c) for c in base]], project(n, enriched, original + added)]
    )
    strict = [r for r in enriched if len(r["nodes"]) >= 2]
    cols = sorted(rows[0]["features"]) + added
    require(np.isfinite(x).all(), "Account values")
    return x, names, group_matrix(strict, cols), cols
