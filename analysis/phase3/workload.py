"""Secondary objective. Reduce accounts touched subject to training recovery floors."""

import numpy as np

from analysis.discovery.evaluate import match
from analysis.phase3.candidates import restore
from analysis.phase3.common import (
    FOLDS,
    REPORT,
    ROOT,
    SOURCE,
    TRAIN,
    VAL,
    allowed,
    read,
    require,
    save,
)
from analysis.phase3.heads import group_matrix, model, proposal_rows, score_head


def run():
    by = {i: proposal_rows(i) for i in TRAIN}
    rows = [r for i in TRAIN for r in by[i]]
    names = sorted(rows[0]["features"])
    x = group_matrix(rows, names)
    states = []
    for i in TRAIN:
        tab = read(ROOT / "labels" / f"{i}.json")
        states.extend(tab[r["key"]] for r in by[i])
    w = np.array([i for i in TRAIN for _ in by[i]])
    y = np.array(states)
    s = np.full(len(w), np.nan)
    for held in FOLDS:
        v = np.isin(w, held)
        fit = ~v & (y != "ambiguous")
        s[v] = score_head(model("xgb").fit(x[fit], y[fit] == "positive"), x[v])
    require(np.isfinite(s).all(), "Incomplete OOF")
    grid = []
    for weight in [0, 0.002, 0.005, 0.01, 0.015, 0.025, 0.04, 0.06]:
        count = np.zeros((2, 2), int)
        for i in TRAIN:
            targets = read(SOURCE / "truth" / allowed(i))["episodes"]
            ps = [restore(r) for r in by[i]]
            score = dict(zip(ps, s[w == i], strict=True))
            ps.sort(
                key=lambda p, score=score, weight=weight: (
                    weight * len(p.core) - score[p],
                    p.trace,
                )
            )
            for j, k in enumerate((10, 25)):
                count[j] += [
                    len(match(ps[:k], targets, False)),
                    len(set().union(*(p.core for p in ps[:k]))),
                ]
        grid.append(dict(weight=weight, hits=count[:, 0], touched=count[:, 1]))
    winner = min(
        (r for r in grid if (r["hits"] >= 0.97 * grid[0]["hits"]).all()),
        key=lambda r: sum(r["touched"]),
    )
    save(REPORT / "workload.json", dict(grid=grid, choice=winner))
    print(winner)
    rows = [r for i in VAL for r in proposal_rows(i)]
    with np.load(ROOT / "group_scores.npz") as z:
        np.testing.assert_array_equal(z["keys"], [r["key"] for r in rows])
        p = z["candidate_xgb"] - winner["weight"] * np.array([len(r["core"]) for r in rows])
    np.savez(ROOT / "workload.npz", keys=np.array([r["key"] for r in rows]), workload=p)


if __name__ == "__main__":
    run()
