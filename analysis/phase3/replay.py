"""Observed-only CPU scoring. Model directory must come from a trusted local run."""

from time import perf_counter

import joblib
import numpy as np
import psutil

from analysis.phase1.graphs import construct
from analysis.phase3.candidates import extract, restore
from analysis.phase3.common import (
    COLUMNS,
    REPORT,
    ROOT,
    SOURCE,
    VIEWS,
    allowed,
    digest,
    read,
    require,
    save,
)
from analysis.phase3.sage import infer, load


def bundles(mode):
    folder = ROOT / "models" / mode
    records = read(folder / "manifest.json")
    require([r["fold"] for r in records] == list(range(6)), "Missing checkpoint")
    models = [load(folder / f"fold-{r['fold']}.npz", r["sha"]) for r in records]
    require(all(b[0] == mode for b in models), "Architecture mismatch")
    return models


def rank(rows, ids, p):
    require(len(ids) == len(p) and np.isfinite(p).all(), "Score alignment")
    lookup = dict(zip(ids, p, strict=True))
    out = []
    for r in rows:
        if len(r["core"]) < 2:
            continue
        pair = sorted(r["core"], key=lambda k: (-lookup[k], k))[:2]
        out.append(
            dict(
                key=r["key"],
                family=r["family"],
                score=sum(float(lookup[k]) for k in pair) / 2,
                contributors=[(k, float(lookup[k])) for k in pair],
                witnesses=restore(r).trace,
                context=r["context"],
                core=r["core"],
            )
        )
    return sorted(out, key=lambda r: (-r["score"], r["witnesses"]))


def predict(snapshot, models):
    g, trace = construct(snapshot)
    rows = extract(snapshot)["records"]
    p = np.mean([infer(b, g, COLUMNS)[0] for b in models], axis=0, dtype=float)
    return p, rank(rows, trace["accounts"], p)


def motif(snapshot):
    from analysis.phase3.optimize import project

    g, trace = construct(snapshot)
    rows = extract(snapshot)["records"]
    folder = ROOT / "account.joblib"
    spec = read(ROOT / "manifest.json")
    require(digest(folder) == spec["files"][folder.name], "Tree checksum")
    cols = spec["account"]
    base = VIEWS["extended"]
    require(cols[: len(base)] == base, "Schema")
    x = np.column_stack(
        [
            g["x"][:, [COLUMNS.index(c) for c in base]],
            project(len(g["x"]), rows, cols[len(base) + 3 :]),
        ]
    )
    p = joblib.load(folder).predict_proba(x)[:, 1]
    return p, rank(rows, trace["accounts"], p)


def candidate_scores(snapshot):
    """Research challenger. Reload trusted XGBoost, preserve underlying evidence."""
    construct(snapshot)
    rows = [r for r in extract(snapshot)["records"] if len(r["core"]) >= 2]
    if not rows:
        return []
    spec = read(ROOT / "manifest.json")
    file = ROOT / "heads/candidate_xgb.joblib"
    require(
        digest(file) == spec["files"]["heads/candidate_xgb.joblib"], "Candidate digest mismatch"
    )
    names = spec["heads"]["candidate_xgb"]["input"]
    x = np.array([[r["features"][k] for k in names] for r in rows], dtype=float)
    require(np.isfinite(x).all(), "Bad candidate data")
    scores = joblib.load(file).predict_proba(x)[:, 1]
    return sorted(
        [dict(row, score=float(s)) for row, s in zip(rows, scores, strict=True)],
        key=lambda r: (-r["score"], restore(r).trace),
    )


def run():
    snap = read(SOURCE / "observed" / allowed(37))
    tic = perf_counter()
    models = bundles("directed")
    mid = perf_counter()
    p, queue = predict(snap, models)
    end = perf_counter()
    np.testing.assert_allclose(
        p,
        np.mean(
            [np.load(ROOT / "scores" / "directed" / f"{j}-37.npz")["p"] for j in range(6)],
            axis=0,
            dtype=float,
        ),
        atol=1e-6,
    )
    require(queue and len(queue[0]["contributors"]) == 2, "No evidence")
    save(
        REPORT / "replay.json",
        dict(
            load=mid - tic,
            seconds=end - mid,
            peak=psutil.Process().memory_info().peak_wset,
            proposals=len(queue),
        ),
    )


if __name__ == "__main__":
    run()
