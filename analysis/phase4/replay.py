"""Trusted offline bundle and observation-only replay."""

import gzip
import json
import platform
from importlib.metadata import version
from time import perf_counter

import joblib
import numpy as np
import psutil

from analysis.phase1.graphs import construct
from analysis.phase3.candidates import extract, restore
from analysis.phase3.common import (
    COLUMNS,
    FOLDS,
    ROOT,
    SEED,
    SOURCE,
    allowed,
    digest,
    read,
    require,
    save,
)
from analysis.phase3.context_features import ledger, profile
from analysis.phase3.heads import score_head
from analysis.phase3.replay import rank
from analysis.phase3.sage import infer, load
from analysis.phase3.settlement_features import features
from analysis.phase4.base import CT, PRIOR, P, R
from analysis.phase4.hybrid import aggregate, apply, arrays, pool
from scripts.pack import checksums


def package():
    parents = [ROOT, CT, PRIOR]
    files = checksums(P)
    files.pop("manifest.json", None)
    save(
        P / "manifest.json",
        dict(
            version=1,
            files=files,
            folds=FOLDS,
            seed=SEED,
            parents={r.name: digest(r / "manifest.json") for r in parents},
            graphs=[
                [digest(r / f"models/recent/fold-{j}.npz") for r in parents[:2]]
                for j in range(6)
            ],
            profile=arrays(CT / "nodes-1.npz")["names"].tolist(),
            python=platform.python_version(),
            versions={
                k: version(k) for k in ["numpy", "scipy", "scikit-learn", "xgboost", "joblib"]
            },
        ),
    )


def models():
    manifest = read(P / "manifest.json")

    def file(key):
        require(digest(P / key) == manifest["files"][key], "Digest mismatch")
        return P / key

    heads = []
    for j in range(6):
        fold = {
            k: joblib.load(file(f"{k}{j}.joblib"))
            for k in ("account", "group", "tree", "reduced", "candidate")
        }
        for i, r in enumerate([ROOT, CT]):
            fold[r.name] = load(
                r / f"models/recent/fold-{j}.npz",
                manifest["graphs"][j][i],
                manifest["profile"] if i else (),
            )
        heads.append(fold)
    return heads, read(file("columns.json")), manifest["profile"]


def predict(bundle, snap, history):
    heads, schema, profile_names = bundle
    g, trace = construct(snap)
    rows = extract(snap)["records"]
    strict = [r for r in rows if len(r["nodes"]) >= 2]
    require(strict, "No strict proposals for this research batch")
    events, ids = ledger(snap, history)
    a, names, _, _ = profile(events, ids, rows, 29)
    require(names[:21] == profile_names, "Profile order")
    x, cols, z, cols2 = features(g, trace["accounts"], rows)
    active = g["active"]
    x = x[active]
    accounts = np.array(trace["accounts"])[active]

    def select(x, cols, names):
        return x[:, [cols.index(k) for k in names]]

    parts = []
    groups = []
    for b in heads:
        p = score_head(b["tree"], select(x, cols, schema["tree"]))
        u = score_head(b["reduced"], select(x, cols, schema["reduced"]))
        c = score_head(b["candidate"], select(z, cols2, schema["candidate"]))
        h = infer(b[CT.name], g, COLUMNS, a[:, :21].astype("f"))[0][active]
        t = infer(b[ROOT.name], g, COLUMNS)[0][active]
        score = np.column_stack([p, h, t, u]).astype(float)
        extra = select(
            x,
            cols,
            [
                "day_received_count",
                "day_sent_count",
                "relay_count",
                "cycle_count",
                "distribution_count",
            ],
        )
        parts.append(apply(dict(x=score, extra=extra, w=np.zeros(len(p))), b["account"]))
        group = np.column_stack([c, pool(score, accounts, strict)])
        extra = select(z, cols2, ["structure_cycle", "structure_size", "temporal_span"])
        groups.append(apply(dict(x=group, extra=extra, w=np.zeros(len(c))), b["group"]))
    individual = aggregate(parts)
    direct = aggregate(groups)
    return (
        individual,
        direct,
        rank(rows, accounts, individual["logistic"]),
        [restore(r).trace for r in strict],
    )


def run():
    package()
    tic = perf_counter()
    b = models()
    cold = perf_counter() - tic
    times = []
    for i in [37, 38, 39]:
        key = allowed(i)
        snap = read(SOURCE / "observed" / key)
        with gzip.open(SOURCE / "history" / (key + ".gz")) as f:
            hist = json.load(f)
        tic = perf_counter()
        p, q, rows, witness = predict(b, snap, hist)
        times.append(perf_counter() - tic)
        for task, scores in [("account", p), ("group", q)]:
            mask = arrays(P / f"{task}-val.npz")["w"] == i
            ref = arrays(P / f"pred-{task}.npz")
            for k, s in scores.items():
                np.testing.assert_allclose(s, ref[k][mask], atol=1e-6, err_msg=k)
        require(len(rows) == len(witness), "Evidence")
    save(
        R / "runtime.json",
        dict(
            cold=cold,
            latency=times,
            peak=psutil.Process().memory_info().peak_wset,
            models=sum(p.stat().st_size for p in P.glob("*.joblib")),
            graph=sum(
                (r / f"models/recent/fold-{j}.npz").stat().st_size
                for r in (ROOT, CT)
                for j in range(6)
            ),
        ),
    )


if __name__ == "__main__":
    run()
