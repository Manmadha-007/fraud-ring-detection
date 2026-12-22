"""Sensitivity of the frozen relation model to missing and widely shared references."""

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from analysis.phase3.common import COLUMNS, REPORT, VAL, graph, population, read, require, save
from analysis.phase3.replay import bundles
from analysis.phase3.sage import infer


def run():
    models = bundles("relations")
    scenarios = {k: [] for k in ["intact", "missing", "remove_large"]}
    y = []
    ctrl = []
    for i in VAL:
        g = graph(i)
        t = population(i)
        mask = t["eligible"]
        y.extend(t["core"][mask])
        ctrl.extend(t["control"][mask])
        for name, rows in scenarios.items():
            view = g.copy()
            for rel in ("device", "beneficiary"):
                a, r = g[rel + "_index"]
                users = np.unique(np.c_[a, r], axis=0)
                deg = np.bincount(users[:, 1])[r]
                ok = deg <= {"intact": len(mask), "missing": 0, "remove_large": 5}[name]
                view[rel + "_index"] = g[rel + "_index"][:, ok]
                view[rel + "_quality"] = g[rel + "_quality"][ok]
            rows.extend(
                np.mean([infer(m, view, COLUMNS)[0][mask] for m in models], axis=0, dtype=float)
            )
    y = np.asarray(y)
    c = y | np.asarray(ctrl)
    out = {}
    for k, values in scenarios.items():
        p = np.array(values)
        out[k] = dict(
            ap=average_precision_score(y, p),
            roles=roc_auc_score(y[c], p[c]),
            change=np.mean(np.abs(p - scenarios["intact"])),
        )
    require(
        abs(out["intact"]["ap"] - read(REPORT / "accounts.json")["relations"]["ap"]) < 1e-6,
        "Replay mismatch",
    )
    save(REPORT / "robustness.json", out)
    print(out)


if __name__ == "__main__":
    run()
