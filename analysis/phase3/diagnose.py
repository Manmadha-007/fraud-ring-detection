"""Aggregate diagnostics on frozen held training worlds from encoder zero."""

from collections import Counter

import numpy as np

from analysis.phase3.candidates import restore
from analysis.phase3.common import COLUMNS, FOLDS, REPORT, ROOT, graph, population, read, save
from analysis.phase3.heads import proposal_rows
from analysis.phase3.replay import bundles
from analysis.phase3.sage import infer


def run():
    vectors = []
    classes = []
    shifts = []
    patterns = {s: Counter() for s in ["positive", "control"]}
    bundle = bundles("directed")[0]
    for i in FOLDS[0]:
        t = population(i)
        g = graph(i)
        p, z = infer(bundle, g, COLUMNS)
        for label, m in enumerate([t["eligible"] & t["core"], t["control"]]):
            vectors.extend(z[m])
            classes.extend([label] * int(m.sum()))
        # Hold local inputs fixed to isolate message-channel sensitivity.
        idx = np.flatnonzero(g["edge_age"] >= 1440)
        ablated = dict(
            g,
            edge_index=g["edge_index"][:, idx],
            edge_age=g["edge_age"][idx],
            edge_paise=g["edge_paise"][idx],
        )
        delta = p - infer(bundle, ablated, COLUMNS)[0]
        shifts.append(
            [
                np.abs(delta[m]).mean()
                for m in [t["eligible"] & t["core"], t["control"], g["active"]]
            ]
        )
        labels = read(ROOT / "labels" / f"{i}.json")
        for r in proposal_rows(i):
            s = labels[r["key"]]
            if s in patterns and r["family"] == "relay":
                prop = restore(r)
                edges = [e for e in prop.evidence if e.b]
                inward = {e.b for e in edges if e.b != prop.hub}
                src = {e.a for e in edges if e.b in inward}
                if (
                    len(src) == len(inward)
                    and len(edges) == 2 * len(inward)
                    and not src & inward
                ):
                    patterns[s][len(inward)] += 1
    x = np.array(vectors, dtype=float)
    x -= x.mean(0)
    _, _, v = np.linalg.svd(x, full_matrices=False)
    xy = x @ v[:2].T
    limits = np.percentile(xy, [1, 99], axis=0)
    xy = xy.clip(*limits)
    hist = [
        np.histogram2d(*xy[np.array(classes) == j].T, bins=17, range=limits.T)[0]
        for j in range(2)
    ]
    save(
        REPORT / "diagnostics.json",
        dict(grid=hist, shift=np.mean(shifts, 0), patterns=patterns),
    )
    print(patterns, flush=True)


if __name__ == "__main__":
    run()
