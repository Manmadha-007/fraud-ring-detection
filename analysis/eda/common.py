"""Aggregate-only EDA. No estimator, preprocessing fit or prediction."""

import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "reports" / "eda"
OUT.mkdir(parents=True, exist_ok=True)


def verify(folder):
    for key, value in json.loads((folder / "checksums.json").read_bytes()).items():
        with (folder / key).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != value:
                raise ValueError(f"Changed input {key}")


def save(name, obj):
    def native(value):
        if isinstance(value, np.generic):
            return value.item()
        raise TypeError(type(value))

    (OUT / name).write_text(
        json.dumps(obj, indent=2, default=native, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def dist(x):
    if not len(x):
        return {"n": 0}
    q = np.percentile(x, [0, 25, 50, 75, 95, 99, 100])
    return {
        "n": len(x),
        "mean": float(np.mean(x)),
        **dict(zip(["min", "q1", "median", "q3", "p95", "p99", "max"], q, strict=True)),
    }


def graph(n, u, v):
    """Multigraph degree counts retain events. Topology uses distinct, non-loop edges."""
    u, v = np.asarray(u, dtype="int32"), np.asarray(v, dtype="int32")
    keep = u != v
    a = csr_matrix((np.ones(keep.sum(), dtype="int32"), (u[keep], v[keep])), shape=(n, n))
    indeg = np.bincount(a.indices, minlength=n)
    outdeg = np.diff(a.indptr)
    degree = indeg + outdeg
    events = np.asarray(a.sum(axis=1)).ravel() + np.asarray(a.sum(axis=0)).ravel()
    size = max(1, int(np.ceil(n * 0.01)))
    components, weak = connected_components(a, directed=True, connection="weak")
    _, strong = connected_components(a, directed=True, connection="strong")
    return {
        "nodes": n,
        "edges": len(u),
        "loops": len(u) - int(keep.sum()),
        "unique_pairs": a.nnz,
        "repeat_nonloop": int(keep.sum() - a.nnz),
        "isolates": int((degree == 0).sum()),
        "in_and_out": int(((indeg > 0) & (outdeg > 0)).sum()),
        "weak_components": components,
        "largest_weak": np.bincount(weak).max(),
        "largest_strong": np.bincount(strong).max(),
        "in_degree": dist(indeg),
        "out_degree": dist(outdeg),
        "degree": dist(degree),
        "top1pct_incidence": float(np.sort(events)[-size:].sum() / max(events.sum(), 1)),
        "reciprocated_pairs": a.minimum(a.T).nnz,
        "max_pair_multiplicity": a.data.max(initial=0),
    }
