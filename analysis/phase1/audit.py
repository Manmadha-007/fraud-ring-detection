"""Train-only supervision and aggregate readiness diagnostics. Never fit or rank."""

import json
from collections import Counter

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import rankdata

from analysis.phase1.graphs import COLUMNS, OUT, SOURCE
from scripts.pack import DATA, REPO, build, checksums, digest, dump

TARGET = DATA / "relay-v3-phase1-supervision"
REPORT = REPO / "reports/phase1"


def read(path):
    return json.loads(path.read_bytes())


def labels(accounts, active, episodes):
    # Conservative training option. Preserve the original active-core target separately.
    lookup = {a: i for i, a in enumerate(accounts)}
    original = np.zeros(len(accounts), bool)
    passive = np.zeros_like(original)
    unconfirmed = np.zeros_like(original)
    family = Counter(relay=0, cycle=0, distribution=0)
    for e in episodes:
        group = [lookup[a] for a in e["core"]]
        if original[group].any():
            raise ValueError("Overlapping truth")
        original[group] = True
        if e["family"] == "distribution":
            passive[[lookup[a] for a in e["relays"]]] = True
        if e["family"] == "relay" and e["exit_id"] not in e["visible"]:
            unconfirmed[lookup[e["collector"]]] = True
        family[e["family"]] += int((active & ~passive & ~unconfirmed)[group].sum())
    mask = active & ~passive & ~unconfirmed
    stats = dict(
        positive=int((original & mask).sum()),
        original=int((original & active).sum()),
        recipients=int((active & passive).sum()),
        collectors=int((active & unconfirmed).sum()),
        inactive_core=int((original & ~active).sum()),
        negative=int((active & ~original).sum()),
        **family,
    )
    return dict(
        core=original, eligible=mask, passive=passive, unsupported_collector=unconfirmed
    ), stats


def inspect(g):
    x = g["x"]
    n = len(x)
    a, b = g["edge_index"]
    adjacency = csr_matrix((np.ones(len(a), dtype=np.float32), (a, b)), shape=(n, n))
    for h in [adjacency, adjacency.T]:
        degree = h.sum(axis=1).A1
        means = (h @ x) / np.maximum(degree[:, None], 1)
        if not np.isfinite(means).all() or means.shape != x.shape:
            raise ValueError("Aggregation failed")
        for i in np.argsort(degree)[-3:]:
            nbr = b[a == i] if h is adjacency else a[b == i]
            np.testing.assert_allclose(means[i], x[nbr].mean(axis=0), atol=1e-4, rtol=1e-4)
    _, scc = connected_components(adjacency, connection="strong")
    stats = dict(
        accounts=n,
        active=int(g["active"].sum()),
        transfers=len(a),
        exits=len(g["exit_node"]),
        pairs=adjacency.nnz,
        isolates=int(((adjacency.getnnz(axis=1) + adjacency.getnnz(axis=0)) == 0).sum()),
        strong=int(np.bincount(scc).max()),
        bytes=sum(v.nbytes for v in g.values()),
    )
    for k in ("device", "beneficiary"):
        u, v = g[k + "_index"]
        stats[k + "_links"] = len(u)
        stats[k + "_refs"] = len(np.unique(v))
        stats[k + "_accounts"] = len(np.unique(u))
    return stats


def summarize(x, y, control):
    p = x[y]
    b = x[~y]
    c = x[control]
    if not (len(p) and len(c) and len(b)) or not np.isfinite(x).all():
        raise ValueError("Empty or nonfinite")

    def auc(a, b):
        ranks = rankdata(np.concatenate((a, b), axis=0), axis=0)
        return (ranks[: len(a)].mean(axis=0) - (len(a) + 1) / 2) / len(b)

    rates = auc(p, b)
    against = auc(p, c)
    quant = np.percentile(x, [0, 50, 95, 100], axis=0)
    features = {}
    for j, k in enumerate(COLUMNS):
        features[k] = dict(
            auc=rates[j],
            control_auc=against[j],
            zero=float((x[:, j] == 0).mean()),
            quantiles=quant[:, j].tolist(),
            positive=float(p[:, j].mean()),
            negative=float(b[:, j].mean()),
            control=float(c[:, j].mean()),
        )
    corr = np.corrcoef(x.T)
    correlated = [
        [COLUMNS[i], COLUMNS[j], float(corr[i, j])]
        for i, j in zip(*np.where(np.triu(abs(corr), 1) > 0.9), strict=True)
    ]
    if not np.isfinite(corr).all():
        raise ValueError("Constant feature")
    return dict(features=features, correlated=correlated, controls=len(c))


def run():
    reference = read(REPO / "reports/discovery/profiles.json")
    schema = read(OUT / "schema.json")
    if schema["columns"] != COLUMNS or checksums(OUT) != read(OUT / "checksums.json"):
        raise ValueError("Graph inventory")
    worlds = []
    matrices = []
    ys = []
    controls = []
    inventory = Counter()
    source_hash = read(SOURCE / "checksums.json")
    with build(TARGET) as root:
        for m in schema["worlds"]:
            name = m["name"]
            split = m["split"]
            path = OUT / split / (name + ".npz")
            with np.load(path, allow_pickle=False) as disk:
                g = dict(disk)
            stats = inspect(g)
            inventory[split] += 1
            inventory["payments"] += stats["transfers"] + stats["exits"]
            inventory["links"] += stats["device_links"] + stats["beneficiary_links"]
            if split != "train":
                continue
            obs = read(SOURCE / "observed/train" / (name + ".json"))
            trace = read(OUT / "train" / (name + ".json"))
            ids = trace["accounts"]
            if ids != [r["id"] for r in obs["accounts"]]:
                raise ValueError("Account join")
            src, dst = g["edge_index"]
            reconstructed = {
                k: (ids[i], ids[j], v)
                for k, i, j, v in zip(
                    trace["transfers"], src, dst, g["edge_paise"], strict=True
                )
            }
            reconstructed.update(
                {
                    k: (ids[i], None, v)
                    for k, i, v in zip(
                        trace["exits"], g["exit_node"], g["exit_paise"], strict=True
                    )
                }
            )
            if reconstructed != {
                r["id"]: (r["sender"], r["receiver"], r["amount_paise"])
                for r in obs["payments"]
            }:
                raise ValueError("Trace mismatch")
            key = "truth/train/" + name + ".json"
            if digest(SOURCE / key) != source_hash[key]:
                raise ValueError("Truth integrity")
            truth = read(SOURCE / key)
            target, counts = labels(ids, g["active"], truth["episodes"])
            np.savez(root / (name + ".npz"), **target)
            mask = target["eligible"]
            matrices.append(g["x"][mask])
            ys.append(target["core"][mask])
            benign = set(truth["benign_cohorts"]["settlement"])
            controls.append(np.array([a in benign for a in ids])[mask] & ~ys[-1])
            worlds.append(stats | counts)
        dump(
            root / "alignment.json", dict(graph_digest=digest(OUT / "checksums.json"), train=36)
        )
    report = summarize(np.vstack(matrices), np.concatenate(ys), np.concatenate(controls))
    prev = reference["refined"]["graph"]
    for k, values in [
        ("repeat", [1 - w["pairs"] / w["transfers"] for w in worlds]),
        ("isolates", [w["isolates"] / w["accounts"] for w in worlds]),
        ("scc", [w["strong"] / w["accounts"] for w in worlds]),
    ]:
        if not np.isclose(np.mean(values), prev[k]):
            raise ValueError("Previous EDA disagrees")
    report.update(
        inventory=inventory,
        worlds=worlds,
        reference={k: r["graph"] for k, r in reference.items()},
    )
    native = json.loads(json.dumps(report, default=lambda x: x.item(), allow_nan=False))
    dump(REPORT / "summary.json", native)
    print(inventory, sum(map(Counter, worlds), Counter()), flush=True)


if __name__ == "__main__":
    run()
