"""Replay discovery before reading truth. Rematch every workload independently."""

import math
from collections import Counter, defaultdict
from datetime import datetime

import numpy as np

from analysis.discovery.evaluate import match
from analysis.discovery.search import propose
from analysis.phase2.inputs import (
    PRIVATE,
    REPORT,
    SOURCE,
    allowed,
    collect,
    read,
    require,
    save,
)
from analysis.phase2.metrics import div, predictions

FAMILIES = ("relay", "cycle", "distribution")


def comparator(p, devices, past):
    transfers = [e for e in p.evidence if e.b]
    inbound = {e.b: e for e in transfers if e.b != p.hub}
    onward = {e.a: e for e in transfers if e.a in inbound}
    fast = sum(onward[a].t - inbound[a].t <= 900 for a in onward) / len(onward)
    iv = sum(e.value for e in inbound.values())
    ov = sum(e.value for e in onward.values())
    ratio = min(iv, ov) / max(iv, ov)
    shared = 0
    for refs in devices.values():
        quality = sorted((refs[a] for a in p.core if a in refs), reverse=True)
        if len(quality) >= 2:
            shared = max(shared, quality[1] * math.log(4) / math.log(2 + len(refs)))
    repeat = sum(all((e.a, e.b) in day for e in transfers) for day in past) / 4
    return 100 * max(0, min(1, 0.4 + 0.25 * fast + 0.2 * shared + 0.15 * ratio - 0.2 * repeat))


def judge(rows, truth, benign, hubs, structural=False):
    matched = match(rows, truth, structural)
    actors = {a for p in rows for a in p.core}
    r = Counter(
        alerts=len(rows),
        hits=len(matched),
        truth=len(truth),
        innocent=len(actors & benign),
        benign=len(benign),
        hub=len(actors & hubs),
        hubs=len(hubs),
        miss=len(truth) - len(matched),
    )
    for f in FAMILIES:
        r[f] = sum(p.family == f for p in matched.values())
        r[f + "_truth"] = sum(e["family"] == f for e in truth)
    return r


def summarize(rows):
    t = Counter()
    for r in rows:
        t.update(r)
    a, b, c = t["alerts"], t["hits"], t["truth"]
    rng = np.random.default_rng(3395)
    counts = np.array([[r["alerts"], r["hits"], r["truth"]] for r in rows])
    x, y, z = counts[rng.integers(len(rows), size=(1000, len(rows)))].sum(axis=1).T
    return dict(
        t,
        precision=div(b, a),
        recall=div(b, c),
        f1=div(2 * b, a + c),
        ci=np.quantile(2 * y / np.maximum(x + z, 1), [0.025, 0.975]),
    )


def run():
    va, _ = collect("validation")
    scores = predictions(va, "validation")
    metrics = read(REPORT / "metrics.json")
    models = metrics["keys"]
    training = Counter()
    tables = defaultdict(list)
    for i in range(1, 49):
        key = allowed(i)
        snap = read(SOURCE / "observed" / key)
        props = propose(snap)
        strict = [p for p in props if len(p.core) >= 2]
        t = read(SOURCE / "truth" / key)
        truth = t["episodes"]
        if i <= 36:
            training.update(
                dict(
                    episodes=len(truth),
                    proposals=len(props),
                    structural=len(match(props, truth)),
                    strict=len(match(strict, truth, False)),
                )
            )
            continue
        world = va["world"] == i
        ids = va["account"][world]
        benign = set(ids[va["y"][world] == 0])
        hubs = benign.intersection(
            set().union(
                *(
                    t["benign_cohorts"][k]
                    for k in ("merchant", "payment_processor", "subscription", "ecommerce")
                )
            )
        )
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
        tables["structural"].append(judge(props, truth, benign, hubs, True))
        tables["strict"].append(judge(strict, truth, benign, hubs))
        scoremap = {k: dict(zip(ids, scores[k][world], strict=True)) for k in models}
        for lane in ("all", "relay"):
            group = [p for p in strict if lane == "all" or p.family == "relay"]
            targets = [e for e in truth if lane == "all" or e["family"] == "relay"]
            for name in ["order", *models] + (["formula"] if lane == "relay" else []):
                if name == "order":
                    order = group
                elif name == "formula":
                    order = sorted(
                        group, key=lambda p: (-comparator(p, devices, past), p.trace)
                    )
                else:
                    values = scoremap[name]

                    def priority(p, lookup=values):
                        return -sum(
                            sorted([lookup[a] for a in p.core], reverse=True)[:2]
                        ) / 2, p.trace

                    order = sorted(group, key=priority)
                for budget in (5, 10, 15, 20, 25, 50):
                    tables[f"{lane}/{name}/{budget}"].append(
                        judge(order[:budget], targets, benign, hubs)
                    )
    require(
        training == Counter(episodes=691, proposals=4105, structural=637, strict=488),
        "Discovery drift",
    )
    data = {k: summarize(v) for k, v in tables.items()}
    save(PRIVATE / "ring_worlds.json", tables)
    save(REPORT / "rings.json", dict(train=training, validation=data))
    print(training, data["strict"], flush=True)


if __name__ == "__main__":
    run()
