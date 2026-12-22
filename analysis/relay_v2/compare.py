"""Recompute both releases from observations. Never use evaluation labels."""

import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from itertools import pairwise

import networkx as nx
import numpy as np
from scipy.spatial.distance import jensenshannon
from scipy.stats import spearmanr, wasserstein_distance

from analysis.relay_v2.benchmark import baseline
from scripts.pack import DATA, REPO

sys.path.insert(0, str(REPO / "analysis/eda"))
from common import dist, graph, verify
from relay import paths

OUT = REPO / "reports/eda-v2"
GROUPS = ["core", "settlement", "other"]
HUBS = ["merchant", "subscription", "ecommerce", "payment_processor"]
BINS = {
    "inr": np.geomspace(1, 200000, 55),
    "gap": np.geomspace(1, 12000, 42),
    "delay": [0, 1, 2, 5, 10, 30, 60, 360, 20000],
    "degree": np.geomspace(1, 2000, 36),
    "strength": np.geomspace(1, 1e8, 50),
    "activity": np.geomspace(1, 2000, 36),
    "component": np.geomspace(1, 2000, 24),
    "turnover": np.geomspace(1, 1e8, 50),
}
DAY = timedelta(days=1)


def read(path):
    return json.loads(path.read_bytes())


def candidates(day):
    """Freeze search and a sensitivity probe before opening training truth."""
    options = paths(day)
    # Retain up to eight latest distinct last hops per exit, preserving tied times.
    by = {p["id"]: p for p in day}
    capped = {}
    for k, choices in options.items():
        latest = {}
        for a, legs in choices:
            latest[a] = max(latest.get(a, -1), by[legs[-1]]["time"])
        threshold = sorted(latest.values(), reverse=True)[min(7, len(latest) - 1)]
        capped[k] = [(a, legs) for a, legs in choices if latest[a] >= threshold]
    coarse = paths([dict(p, time=p["time"] // 15) for p in day])
    return options, capped, coarse


def coverage(t, by, proposals, summary, series):
    others = t["benign_cohorts"]
    hubs = set().union(*(others[k] for k in HUBS))
    core = {a for e in t["episodes"] for a in e["core"]}
    for key, probe in zip(["full", "cap", "coarse"], proposals, strict=True):

        def inc(name, n=1, key=key):
            summary[key + "_" + name] += n

        participants = set()
        for k, opts in probe.items():
            relays = {a for a, _ in opts}
            node = by[k]["sender"]
            participants.update(relays | {node})
            count = len(relays) * (len(relays) - 1) // 2
            inc("pairs", count)
            inc("hub_pairs", count * (node in hubs))
            inc("paths", len(opts))
            inc("benign", node not in core)
        inc("eligible", len(probe))
        inc("touched_core", len(core & participants))
        inc("touched_other", len(participants - core))
        for e in t["episodes"]:
            w = set(e["witnesses"])
            exit_id = next((i for i in w if i in by and not by[i]["receiver"]), None)
            if exit_id is None:
                inc("no_exit")
                continue
            if not w <= by.keys():
                inc("missing_leg")
                continue
            opts = probe.get(exit_id, [])
            for limit in (2, 3):
                valid = [
                    (a, leg)
                    for a, leg in opts
                    if len(leg) <= limit
                    and set(leg) <= w
                    and by[leg[0]]["sender"] in e["payers"]
                ]
                ok = (
                    len({a for a, _ in valid}) >= 2
                    and {i for _, leg in valid for i in leg} | {exit_id} == w
                )
                inc("reach" + str(limit), int(ok))
                if limit == 3 and not ok:
                    inc("unreached")
    for e in t["episodes"]:
        series["size"].append(len(e["core"]))
        series["span"].append(
            (
                datetime.fromisoformat(e["end"]) - datetime.fromisoformat(e["start"])
            ).total_seconds()
            / 60
        )
        summary["latent_no_exit"] += int("exit_id" in e and not e["exit_id"])
        summary["complete"] += int(set(e["witnesses"]) <= by.keys())
    return core


def analyze(root, meta, series, pool):
    if meta["split"] != "train":
        raise ValueError("Training data only")
    key = "train/" + meta["id"] + ".json"
    s = read(root / "observed" / key)
    ps = s["payments"]
    cut = datetime.fromisoformat(s["cutoff"])
    ids = {a["id"]: i for i, a in enumerate(s["accounts"])}
    n = len(ids)
    for p in ps + s["associations"]:
        at = datetime.fromisoformat(p["occurred_at"])
        p["time"] = int((at - cut + 8 * DAY).total_seconds() / 60)
        p["lag"] = int((datetime.fromisoformat(p["available_at"]) - at).total_seconds() / 60)
    day = [p for p in ps if p["time"] > 7 * 1440]
    by = {p["id"]: p for p in day}
    proposals = candidates(day)
    t = read(root / "truth" / key)
    stats = Counter(
        registered=n,
        episodes=len(t["episodes"]),
        payments=len(ps),
        duplicates=len(ps)
        - len({(p["time"], p["sender"], p["receiver"], p["amount_paise"]) for p in ps}),
    )
    core = coverage(t, by, proposals, stats, series)
    stats["core"] = len(core)
    new = {
        a["id"] for a in s["accounts"] if datetime.fromisoformat(a["opened_at"]) > cut - 8 * DAY
    }
    stats["new"] = len(new)
    stats["new_core"] = len(new & core)
    stats["device_count"] = sum(x["kind"] == "device" for x in s["associations"])
    stats["beneficiary_count"] = len(s["associations"]) - stats["device_count"]
    settlement = set(t["benign_cohorts"]["settlement"])
    w = {i for e in t["episodes"] for i in e["witnesses"]}
    dev = defaultdict(set)
    ben = defaultdict(set)
    refs = defaultdict(set)
    seen = set()
    for x in s["associations"]:
        a = x["account"]
        k = (x["kind"], x["provider"], x["reference"])
        refs[k].add(a)
        if x["kind"] == "device":
            dev[a].add(k)
            seen.add((a, x["time"]))
        else:
            ben[a].add(k)
    prior = set()
    sent = defaultdict(list)
    inc = defaultdict(list)
    history = defaultdict(list)
    incoming = Counter()
    sent_value = Counter()
    outgoing = Counter()
    g = nx.DiGraph()
    g.add_nodes_from(ids)
    u, v = [], []
    date = cut + timedelta(minutes=330) - 8 * DAY
    for p in ps:
        a, b = p["sender"], p["receiver"]
        amt = p["amount_paise"] / 100
        m = p["time"]
        outgoing[a] += amt
        history[a].append(m)
        if b:
            incoming[b] += amt
            sent_value[a] += amt
            g.add_edge(a, b)
            u.append(ids[a])
            v.append(ids[b])
        local = date + timedelta(minutes=m)
        pool["clock"][local.weekday(), local.hour] += 1
        series["inr"].append(amt)
        series["delay"].append(p["lag"])
        stats["below200"] += amt < 200
        if m <= 7 * 1440:
            prior.add((a, b))
            continue
        z = "witness" if p["id"] in w else "background"
        stats[z] += 1
        stats[z + "_lag"] += p["lag"] > 0
        stats[z + "_fraction"] += amt % 1 != 0
        stats[z + "_first"] += p["id"][0] in "01234567"
        stats[z + "_round_clock"] += m % 15 == 0
        stats[z + "_night"] += local.hour < 6
        stats[z + "_whole"] += p["amount_paise"] % 100 == 0
        stats[z + "_early"] += m <= 7 * 1440 + 720
        if b:
            stats["edges" + str(int(a in core) + int(b in core))] += 1
            stats["core_out"] += a in core
            inc[b].append(m)
            stats["persistent"] += (a, b) in prior
            stats["transfers"] += 1
        sent[a].append(p)
    active = set(inc) | set(sent)
    stats["active"] = len(active)
    stats["active_core"] = len(active & core)
    for e in t["episodes"]:
        stats["shared_episodes"] += any(len(refs[k]) > 1 for a in e["relays"] for k in dev[a])
    cohorts = defaultdict(Counter)
    for a in active:
        group = "core" if a in core else "settlement" if a in settlement else "other"
        out = sent[a]
        times = inc[a]
        gaps = [p["time"] - m for p in out if p["receiver"] for m in times if m < p["time"]]
        if gaps:
            series["forward_" + group].append(min(gaps))
        fast = bool(gaps and min(gaps) <= 15)
        coarse = any(
            p["receiver"] and p["time"] // 15 - m // 15 == 1 for p in out for m in times
        )
        frac = any(p["amount_paise"] % 100 for p in out)
        exact = any((a, m - 1) in seen for m in times)
        both = bool(times and out)
        repeat = any((a, p["receiver"]) in prior for p in out)
        shared = any(len(refs[x]) > 1 for x in dev[a])
        bene = any(len(refs[x]) > 1 for x in ben[a])
        delayed = any(p["lag"] for p in out)
        cohorts[group].update(
            dict(
                n=1,
                both=both,
                frac=frac,
                exact=exact,
                shared=shared,
                bene=bene,
                repeat=repeat,
                fast=fast,
                coarse=coarse,
                missing_device=not dev[a],
                missing_ben=not ben[a],
                delay=delayed,
                either=frac or exact or shared,
                activity=len(out) + len(times),
                joint=both and (frac or exact) and not delayed,
                both_refs=shared and bene,
                incoming=len(times),
                outgoing=len(out),
                repeated_value=len(out) > len({p["amount_paise"] for p in out}),
                prior_active=any(m <= 7 * 1440 for m in history[a]),
            )
        )
        # Compare joint binary signatures before/after removing observation detail.
        for label, bits in [
            ("detail", [both, frac, exact, shared, bene, repeat, fast, delayed]),
            ("no_device", [both, frac, bene, repeat, fast, delayed]),
            ("reduced", [both, bene, repeat, coarse]),
        ]:
            pool[label][group][sum(int(bit) << i for i, bit in enumerate(bits))] += 1
    for k, kind in t.get("types", {}).items():
        pool["types"][kind].update(
            dict(
                n=1,
                active=k in active,
                orders=len(history[k]),
                turnover=round((incoming[k] + outgoing[k]) * 100),
            )
        )
        series["opening"].append(t["opening"][k] / 100)
        series["closing"].append(t["closing"][k] / 100)
    for field in ["late", "missing"]:
        stats[field] = len(t.get(field, []))
    stats["declined"] = t.get("declined_35d", 0)
    stats["exits"] = len(day) - stats["transfers"]
    stats["new_active"] = len(new & active)
    stats["exited_paise"] = sum(
        p["amount_paise"]
        for p in ps + t.get("missing", []) + t.get("late", [])
        if not p["receiver"]
    )
    for field in ["opening", "closing"]:
        stats[field + "_paise"] = sum(t.get(field, {}).values())
    for name in ["full", "coarse", "cap"]:
        if (
            sum(
                stats[name + "_" + k] for k in ("reach3", "no_exit", "missing_leg", "unreached")
            )
            != stats["episodes"]
        ):
            raise ValueError("Episode counts do not reconcile")
    for a in ids:
        seq = history[a]
        series["gap"].extend(y - x for x, y in pairwise(seq))
        series["activity"].append(len(seq))
        series["degree"].append(g.degree(a))
        series["turnover"].append(incoming[a] + outgoing[a])
        series["strength"].append(incoming[a] + sent_value[a])
        pool["flow"][min(8, g.in_degree(a)), min(8, g.out_degree(a))] += 1
    # Snapshot topology ignores exits and association edges.
    net = graph(n, u, v)
    undirected = g.to_undirected()
    sizes = list(map(len, nx.connected_components(undirected)))
    series["component"].extend(sizes)
    communities = nx.community.louvain_communities(undirected, seed=7)
    net.update(
        clustering=nx.average_clustering(undirected),
        communities=len(communities),
        modularity=nx.community.modularity(undirected, communities),
        reciprocity=nx.reciprocity(g),
        largest_fraction=max(sizes) / n,
        max_degree_centrality=max(nx.degree_centrality(undirected).values()),
        activity_value_rho=float(
            spearmanr([len(history[a]) for a in ids], [outgoing[a] for a in ids]).statistic
        ),
    )
    if not pool["example"]:
        # An observed two-path example only. Never export identifiers or roles.
        for end, opts in proposals[0].items():
            short = {a: legs for a, legs in opts if len(legs) == 2}
            if len(short) >= 2:
                legs = list(short.values())[:2]
                if len({by[w]["sender"] for row in legs for w in row}) == 4:
                    pool["example"] = [
                        (by[w]["time"] - by[end]["time"], round(by[w]["amount_paise"] / 100))
                        for row in legs
                        for w in row
                    ]
                    break
    return dict(
        counts=stats, cohorts=cohorts, graph=net, amount=dist(series["inr"][-len(ps) :])
    )


def summarize(version):
    root = DATA / ("relay-" + version)
    verify(root)
    inventory = defaultdict(Counter)
    rows = []
    series = defaultdict(list)
    pool = dict(
        clock=np.zeros((7, 24), int),
        flow=np.zeros((9, 9), int),
        types=defaultdict(Counter),
        example=[],
    )
    labels = ["detail", "no_device", "reduced"]
    for label in labels:
        pool[label] = defaultdict(Counter)
    for meta in read(root / "manifest.json")["worlds"]:
        split = meta["split"]
        if split == "teaching":
            continue
        inventory[split].update(
            {
                k: meta[k]
                for k in ["payments", "accounts", "associations", "episodes", "core_accounts"]
            }
        )
        inventory[split]["worlds"] += 1
        if split == "train":
            rows.append(analyze(root, meta, series, pool))
    summary = Counter()
    cohorts = defaultdict(Counter)
    for row in rows:
        summary.update(row["counts"])
        for name, c in row["cohorts"].items():
            cohorts[name].update(c)
    # Total variation of empirical signatures, not held-out classification scores.
    tv = {}
    for label in labels:

        def rates(group, source=pool[label]):
            return np.array([source[group][i] / cohorts[group]["n"] for i in range(256)])

        tv[label] = {g: np.abs(rates("core") - rates(g)).sum() / 2 for g in GROUPS[1:]}
        del pool[label]
    if version == "v1":
        old = read(REPO / "reports/eda/training.json")
        for k, orig in zip(
            GROUPS, ["core", "settlement", "other_excl_settlement"], strict=True
        ):
            for a, b in zip(
                ["n", "frac", "exact", "both", "bene", "fast", "repeat", "shared"],
                [
                    "count",
                    "nonwhole_out",
                    "device_one_min_before_receipt",
                    "in_and_out",
                    "shared_beneficiary",
                    "fast",
                    "repeat_out",
                    "shared_device",
                ],
                strict=True,
            ):
                if cohorts[k][a] != old["signals"][orig][b]:
                    raise ValueError((k, a, cohorts[k][a]))
        for a, b in zip(
            ["full_reach3", "full_eligible", "full_benign", "full_hub_pairs", "full_pairs"],
            [
                "full_paths_3",
                "eligible_exits",
                "eligible_benign_exits",
                "hub_pairs",
                "relay_pair_options",
            ],
            strict=True,
        ):
            if summary[a] != old["totals"][b]:
                raise ValueError(a)
    hist = {k: np.histogram(series[k], bins=edges)[0] for k, edges in BINS.items()}
    print(version, dict(summary), flush=True)
    return dict(
        inventory=inventory,
        worlds=rows,
        totals=summary,
        cohorts=cohorts,
        tv=tv,
        distributions={k: dist(v) for k, v in series.items()},
        hist=hist,
        **pool,
    ), series


def run():
    OUT.mkdir(exist_ok=True, parents=True)
    ibm = baseline()
    a, x = summarize("v1")
    b, y = summarize("v2")
    distances = {k: wasserstein_distance(x[k], y[k]) for k in BINS}
    del y
    c, z = summarize("v2-revision")
    result = dict(
        ibm=ibm,
        v1=a,
        v2=b,
        revised=c,
        revision_wasserstein={k: wasserstein_distance(x[k], z[k]) for k in BINS},
        revision_hour_js=jensenshannon(a["clock"].sum(axis=0), c["clock"].sum(axis=0), base=2),
        bins=BINS,
        wasserstein=distances,
        hour_js=jensenshannon(a["clock"].sum(axis=0), b["clock"].sum(axis=0), base=2),
    )

    def native(v):
        return v.tolist()

    (OUT / "summary.json").write_text(
        json.dumps(result, default=native, allow_nan=False, indent=1) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    run()
