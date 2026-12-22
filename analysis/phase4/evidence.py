"""Aggregate case analysis without public account or witness identifiers."""

import numpy as np

from analysis.discovery.evaluate import match
from analysis.phase3.candidates import restore
from analysis.phase3.common import SOURCE, VAL, allowed, read, require, save
from analysis.phase3.heads import proposal_rows
from analysis.phase4.base import PRIOR, P, R
from analysis.phase4.hybrid import arrays


def run():
    group = arrays(P / "group-val.npz")
    p = arrays(P / "pred-group.npz")
    base = arrays(PRIOR / "group-validation.npz")["context"]
    records = []
    names = ["candidate", "logistic", "rank", "trees", "seed3"]
    hits = {key: set() for key in names}
    for i in VAL:
        idx = group["w"] == i
        truth = read(SOURCE / "truth" / allowed(i))["episodes"]
        rows = proposal_rows(i)
        props = [restore(r) for r in rows]
        for k in names:
            s = (base if k == "candidate" else p[k])[idx]
            lookup = dict(zip(props, s, strict=True))
            chosen = sorted(props, key=lambda r, lookup=lookup: (-lookup[r], r.trace))[:25]
            result = match(chosen, truth, False)
            hits[k].update((i, key) for key in result)
            if k == "logistic":
                available = set(match(props, truth, False).values())
                for r, prop, c in zip(rows, props, group["ctrl"][idx], strict=True):
                    label = (
                        "control_alert"
                        if c and prop in chosen
                        else "missed"
                        if prop in available and prop not in chosen
                        else "hit"
                        if prop in result.values()
                        else None
                    )
                    if label:
                        f = r["features"]
                        records.append(
                            (
                                label,
                                [
                                    len(r["core"]),
                                    len(r["evidence"]),
                                    f["temporal_span"],
                                    f["history_reused"],
                                    lookup[prop],
                                ],
                            )
                        )
    cases = {}
    for label in ("control_alert", "missed", "hit"):
        arr = [row for state, row in records if state == label]
        cases[label] = dict(count=len(arr), median=np.median(arr, axis=0))
    require(len(hits["candidate"]) == 89, "Benchmark")
    save(
        R / "cases.json",
        dict(
            cases=cases,
            names=names,
            shared=[[len(hits[k] & hits[j]) for j in names] for k in names],
        ),
    )


if __name__ == "__main__":
    run()
