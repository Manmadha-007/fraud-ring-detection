"""Offline train-only proposal audit. Never pass private rows to discovery."""

import sys
from collections import Counter, defaultdict
from datetime import datetime

import numpy as np
from scipy.optimize import linear_sum_assignment

from analysis.discovery.reference import OUT
from analysis.discovery.search import consolidate, discover, jac, maximal, observed
from analysis.relay_v3.compare import read, save, verify
from analysis.relay_v3.generate import FAMILIES, HUBS
from scripts.pack import DATA

ROOTS = {
    "v2": DATA / "relay-v2-revision",
    "v3": DATA / "relay-v3",
    "refined": DATA / "relay-v3-refined",
}


def match(rows, episodes, structural=True, exact=False):
    # Deterministic row and column order for ties in the assignment solver.
    ps = sorted(rows, key=lambda p: (p.family, p.trace))
    gs = sorted(episodes, key=lambda e: e["episode_id"])
    idx = defaultdict(list)
    for j, p in enumerate(ps):
        for x in p.evidence:
            if x.b:
                idx[x.key].append(j)
    w = np.zeros((len(gs), len(ps)))
    for i, e in enumerate(gs):
        start, end = [datetime.fromisoformat(e[k]).timestamp() for k in ("start", "end")]
        truth = set(e["core"])
        transfers = set(e["witnesses"]) - {e["exit_id"]}
        for j in {j for key in transfers for j in idx[key]}:
            p = ps[j]
            if p.family != e["family"] or p.start > end or p.end < start:
                continue
            score = jac(truth, p.members if structural else p.core)
            if exact and (score != 1 or not transfers.issubset(p.trace)):
                continue
            if score >= 0.5:
                w[i, j] = len(gs) + 1 + score
    left, right = linear_sum_assignment(w, maximize=True)
    return {gs[i]["episode_id"]: ps[j] for i, j in zip(left, right, strict=True) if w[i, j]}


def score(raw, limited, final, omitted, active, t):
    truth = t["episodes"]
    positives = {a for e in truth for a in e["core"]}
    controls = t["benign_cohorts"]
    eligible = active - positives
    groups = dict(
        all=eligible,
        hub=eligible.intersection(set().union(*(controls[k] for k in HUBS))),
        settlement=eligible.intersection(controls["settlement"]),
    )
    result = Counter(omitted)
    result.update(dict(active=len(active), episodes=len(truth)))
    for stage, rows in [
        ("raw", raw),
        ("bounded", limited),
        ("merged", consolidate(limited)),
        ("final", final),
    ]:
        matched = match(rows, truth)
        result[stage + "_proposals"] = len(rows)
        result[stage + "_matched"] = len(matched)
        for family in FAMILIES:
            result[family + "_" + stage] = sum(p.family == family for p in matched.values())
    strict = [p for p in final if len(p.core) >= 2]
    f03 = match(strict, truth, False)
    result["f03"] = len(f03)
    result["f03_proposals"] = len(strict)
    result["exact"] = len(match(final, truth, exact=True))
    # Compare with the older reachability count on the same type of evidence.
    for e in truth:
        if e["family"] == "relay" and e["exit_id"]:
            result["full_relay_exit"] += int(
                any(
                    p.family == "relay"
                    and p.hub == e["collector"]
                    and set(e["witnesses"]) <= set(p.trace)
                    for p in final
                )
            )
    result["strict_benign"] = len(eligible.intersection(a for p in strict for a in p.core))
    result["strict_hubs"] = len(groups["hub"].intersection(a for p in strict for a in p.core))
    for family in FAMILIES:
        es = [e for e in truth if e["family"] == family]
        result[family + "_episodes"] = len(es)
        result[family + "_proposals"] = sum(p.family == family for p in final)
        result[family + "_exact"] = len(
            match([p for p in final if p.family == family], es, exact=True)
        )
        for e in es:
            missing = set(e["witnesses"]) - {e["exit_id"]} - set(e["visible"])
            kind = (
                "missing"
                if missing
                else "exit"
                if e["exit_id"] in e["visible"]
                else "hidden"
                if e["exit_id"]
                else "absent"
            )
            for label in [kind, family + "_" + kind]:
                result[label + "_truth"] += 1
                result[label + "_hits"] += int(e["episode_id"] in matched)
    for label, group in groups.items():
        result[label + "_eligible"] = len(group)
        for field in ["core", "members"]:
            result[label + "_" + field] = len(
                group.intersection(a for p in final for a in getattr(p, field))
            )
        result[label + "_matched_core"] = len(
            group.intersection(a for p in matched.values() for a in p.core)
        )
    return result


def audit(version):
    root = ROOTS[version]
    verify(root)
    worlds = []
    for path in sorted((root / "observed/train").glob("world-*.json")):
        edges = list(observed(read(path)))
        active = {x for e in edges for x in (e.a, e.b) if x}
        raw, _ = discover(edges, False)
        limited, omitted = discover(edges)
        final = maximal(consolidate(limited))
        # Read truth only after search and consolidation.
        t = read(root / "truth/train" / path.name)
        stats = score(raw, limited, final, omitted, active, t)
        stats["transfers"] = sum(e.b is not None for e in edges)
        noexit = maximal(consolidate(discover(e for e in edges if e.b)[0]))
        for family in FAMILIES:
            stats[family + "_transfer_only"] = sum(p.family == family for p in noexit)
        worlds.append(stats)
    if len(worlds) != (48 if version == "v2" else 36):
        raise ValueError("Unexpected train inventory")
    total = sum(worlds, Counter())
    print(
        version,
        {
            k: total[k]
            for k in [
                "episodes",
                "final_matched",
                "final_proposals",
                "exact",
                "f03",
                "all_core",
                "hub_core",
            ]
        },
        flush=True,
    )
    save(OUT / (version + ".json"), worlds)


if __name__ == "__main__":
    for version in sys.argv[1:] or ROOTS:
        audit(version)
