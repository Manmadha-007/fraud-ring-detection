"""CPU mean GraphSAGE. Observed arrays in, logits and embeddings out."""

import numpy as np
from scipy.sparse import csr_matrix
from scipy.special import expit

from analysis.phase3.common import COLUMNS, LOCAL, digest, require

MODES = ("directed", "self", "standard", "unique", "recent", "relations", "compact", "long")


def norm(a):
    a = a.tocsr()
    return a.multiply(1 / np.maximum(a.sum(axis=1).A, 1e-12)).tocsr()


def adjacency(g, mode):
    require(mode in MODES, "Unknown aggregation")
    n = len(g["x"])
    src, dst = g["edge_index"]
    ages = g["edge_age"]
    require(
        len(src) == len(ages) == len(g["edge_paise"])
        and np.all(g["edge_paise"] > 0)
        and (src != dst).all()
        and (ages >= 0).all()
        and (ages < 11520).all(),
        "Invalid transfer",
    )
    weight = np.exp2(-ages / 1440).astype("f") if mode == "recent" else np.ones(len(src), "f")
    a = csr_matrix((weight, (dst, src)), shape=(n, n))
    if mode == "self":
        return []
    if mode == "standard":
        return [norm(a)]
    if mode == "unique":
        a.data.fill(1)
    ops = [norm(a), norm(a.T)]
    if mode == "relations":
        for relation in ("device", "beneficiary"):
            u, r = g[relation + "_index"]
            q = g[relation + "_quality"]
            require(np.isfinite(q).all() and ((q >= 0) & (q <= 1)).all(), "Bad link quality")
            h = csr_matrix((q, (u, r)), shape=(n, int(r.max(initial=-1)) + 1))
            # Reference -> account means via a sparse incidence projection, no self.
            shared = (h @ h.T).tocsr()
            shared.setdiag(0)
            shared.eliminate_zeros()
            ops.append(norm(shared))
    return ops


def design(g, mode):
    x = g["x"]
    require(
        x.ndim == 2 and x.shape[1] == len(COLUMNS) and np.isfinite(x).all(), "Feature schema"
    )
    return np.ascontiguousarray(x[:, [COLUMNS.index(c) for c in LOCAL]]), adjacency(g, mode)


def concat(x, ops):
    return np.concatenate([x, *[op @ x for op in ops]], axis=1) if ops else x


INPUTS = len(LOCAL)


def initialize(width, rng, small=False, inputs=INPUTS):
    h, z = (64, 32) if small else (128, 64)

    def weight(a, b):
        return rng.standard_normal((a, b), dtype=np.float32) * np.float32((2 / a) ** 0.5)

    return [
        weight(width * inputs, h),
        np.zeros(h, "f"),
        weight(width * h, z),
        np.zeros(z, "f"),
        weight(z, 1),
        np.zeros(1, "f"),
    ]


def forward(params, x, ops, rng=None):
    w, b, v, c, o, a = params

    def activation(pre):
        mask = (pre > 0).astype(pre.dtype)
        if rng is not None:
            mask *= (rng.random(pre.shape, dtype=np.float32) >= 0.3) / 0.7
        return pre * mask, mask

    h, m = activation(x @ w + b)
    full = concat(h, ops)
    z, r = activation(full @ v + c)
    return (z @ o + a).ravel(), z, (m, full, r)


def gradient(params, x, ops, y, weights, rng=None):
    logits, z, (m, full, r) = forward(params, x, ops, rng)
    loss = (weights * (np.logaddexp(0, logits) - logits * y)).sum()
    d = ((expit(logits) - y) * weights)[:, None]
    dz = (d @ params[4].T) * r
    pieces = np.split(dz @ params[2].T, 1 + len(ops), axis=1)
    dh = pieces[0].copy()
    for mat, piece in zip(ops, pieces[1:], strict=True):
        dh += mat.T @ piece
    dh *= m
    return loss, [x.T @ dh, dh.sum(0), full.T @ dz, dz.sum(0), z.T @ d, d.sum(0)]


def load(path, expected, extra=()):
    require(digest(path) == expected, "Bundle digest mismatch")
    with np.load(path, allow_pickle=False) as f:
        require(
            f["columns"].tolist() == COLUMNS
            and f["local"].tolist() == [*LOCAL, *extra]
            and int(f["version"]) == (2 if extra else 1),
            "Schema mismatch",
        )
        p = [f[f"p{i}"] for i in range(6)]
        mode = str(f["mode"])
        width = {"self": 1, "standard": 2, "relations": 5}.get(mode, 3)
        ref = initialize(
            width, np.random.default_rng(1), mode == "compact", len(LOCAL) + len(extra)
        )
        require(
            mode in MODES
            and all(
                a.shape == b.shape and np.isfinite(a).all() for a, b in zip(p, ref, strict=True)
            ),
            "Weights",
        )
        require(
            f["mean"].shape == f["std"].shape == (len(LOCAL) + len(extra),)
            and np.all(f["std"] > 0)
            and np.isfinite(f["mean"] + f["std"]).all(),
            "Transform",
        )
        return mode, f["mean"], f["std"], p


def infer(bundle, g, columns, profile=None):
    require(list(columns) == COLUMNS, "Feature order")
    mode, mu, sd, p = bundle
    x, ops = design(g, mode)
    if profile is not None:
        require(
            profile.shape == (len(x), len(mu) - len(LOCAL)) and np.isfinite(profile).all(),
            "History features",
        )
        x = np.column_stack([x, profile])
    require(x.shape[1] == len(mu), "Missing profile")
    logits, z, _ = forward(p, concat((x - mu) / sd, ops), ops)
    return expit(logits), z
