"""Training hard-negative composition and descriptive validation stress checks."""

import numpy as np

from analysis.phase2.inputs import COLUMNS, REPORT, collect, read, save
from analysis.phase2.metrics import cohorts, counts, predictions, top


def run():
    d, _ = collect("train")
    g = cohorts(d)
    o = predictions(d, "oof")
    y = d["y"]
    ok = d["eligible"]
    masks = [ok & (y == 1), g["settlement"] & (y == 0), ~g["settlement"] & (y == 0)]
    features = {}
    for name in (
        "day_received_value",
        "day_received_count",
        "day_in_degree",
        "day_fast_onward",
        "week_plus_day_repeat_share",
    ):
        a = d["x"][:, COLUMNS.index(name)]
        features[name] = [np.histogram(a[m], bins=12, range=(0, max(a)))[0] for m in masks]
    hard = {}
    for view in ("local", "extended"):
        s = o[view + "_lr_base"]
        cutoff = np.quantile(s[y == 0], 0.95)
        hard[view] = {
            k: [int(np.sum((s >= cutoff) & m & (y == 0))), int(np.sum(m & (y == 0)))]
            for k, m in g.items()
            if k not in ("relay", "distribution", "cycle")
        }
    va, _ = collect("validation")
    pred = predictions(va, "validation")
    m = read(REPORT / "metrics.json")
    base = m["best"]
    iso = m["winners"]["iso"]
    best = top(pred[base], va["world"], 25)
    anom = top(pred[iso], va["world"], 25)
    labels = va["y"]
    extra = dict(
        overlap=int((best & anom).sum()),
        additional=int(labels[~best & anom].sum()),
        new_reviews=int((~best & anom).sum()),
    )
    costs = {}
    for k, s in pred.items():
        chosen = top(s, va["world"], 100)
        costs[k] = counts(labels, chosen)
    save(
        REPORT / "diagnostics.json",
        dict(features=features, high_scores=hard, anomaly=extra, budget=costs),
    )


if __name__ == "__main__":
    run()
