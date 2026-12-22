"""Keep candidate supervision separate from observable evidence."""

from collections import Counter, defaultdict

import numpy as np

from analysis.discovery.evaluate import match
from analysis.phase1.loader import checked
from analysis.phase3.candidates import extract, restore
from analysis.phase3.common import (
    OUT,
    REPORT,
    ROOT,
    SOURCE,
    TRAIN,
    VAL,
    allowed,
    read,
    require,
    require_audit,
    save,
)


def supervise(rows, t):
    props = [restore(r) for r in rows]
    hits = match(props, t["episodes"])
    controls = match(props, t["controls"])
    chosen = {p for p in hits.values()}
    ctrl = set(controls.values())
    witnesses = {k for e in t["episodes"] for k in e["witnesses"]}
    actors = {a for e in t["episodes"] for a in e["core"]}
    labels = []
    for p in props:
        if p in chosen:
            chosen.remove(p)
            state = "positive"
        elif p.core & actors or set(p.trace) & witnesses:
            state = "ambiguous"
        elif p in ctrl:
            state = "control"
        else:
            state = "background"
        labels.append(state)
    return labels


def run():
    require_audit()
    totals = defaultdict(Counter)
    pooled = defaultdict(list)
    for i in TRAIN + VAL:
        key = allowed(i)
        snap = read(checked(SOURCE, "observed/" + key))
        require(
            [a["id"] for a in snap["accounts"]] == read(checked(OUT, key))["accounts"],
            "Node order",
        )
        doc = extract(snap)
        rows = doc["records"]
        save(ROOT / "observed" / f"{i}.json", doc)
        t = read(checked(SOURCE, "truth/" + key))
        states = supervise(rows, t)
        save(
            ROOT / "labels" / f"{i}.json",
            dict(zip([r["key"] for r in rows], states, strict=True)),
        )
        for row, state in zip(rows, states, strict=True):
            subset = "train" if i <= 36 else "validation"
            lane = "strict" if len(row["nodes"]) >= 2 else "hub"
            totals[subset + "_" + lane][state] += 1
            if i <= 36 and lane == "strict":
                pooled[state].append(row["features"])
    require(
        totals["train_strict"]["positive"] == 488
        and totals["validation_strict"]["positive"] == 172,
        "Candidate counts",
    )
    distributions = {}
    for feature in pooled["positive"][0]:
        distributions[feature] = {
            k: np.percentile([r[feature] for r in data], [10, 25, 50, 75, 90])
            for k, data in pooled.items()
        }
    save(REPORT / "candidates.json", dict(counts=totals, quantiles=distributions))
    print(totals, flush=True)


if __name__ == "__main__":
    run()
