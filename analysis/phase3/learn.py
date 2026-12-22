"""Cross-fitted CPU GraphSAGE. Inner stopping block never includes scored worlds."""

import sys
from time import perf_counter

import numpy as np
import psutil
from scipy.special import expit
from sklearn.metrics import average_precision_score

from analysis.phase3.common import (
    COLUMNS,
    LOCAL,
    REPORT,
    ROOT,
    SEED,
    TRAIN,
    VAL,
    digest,
    graph,
    population,
    require,
    require_audit,
    save,
    split,
    write_np,
)
from analysis.phase3.sage import (
    MODES,
    concat,
    design,
    forward,
    gradient,
    infer,
    initialize,
    load,
)


def train(mode, data, targets, fold, *, root=ROOT, control_weight=1.0, epochs=None, extra=()):
    fit, stop, test = split(fold)
    rng = np.random.default_rng(SEED + fold)
    tic = perf_counter()
    pool = np.vstack([data[i][0] for i in fit])
    mu = pool.mean(axis=0, dtype="d").astype("f")
    sd = pool.std(axis=0, dtype="d").clip(0.01).astype("f")
    del pool
    x = {i: concat((data[i][0] - mu) / sd, data[i][1]) for i in fit + stop}
    params = initialize(len(data[1][1]) + 1, rng, mode == "compact", len(LOCAL) + len(extra))
    means = [np.zeros_like(v) for v in params]
    variances = [np.zeros_like(v) for v in params]
    y = {i: targets[i]["core"].astype("f") for i in fit + stop}
    ok = {i: targets[i]["eligible"] for i in fit + stop}
    positives = sum(y[i][ok[i]].sum() for i in fit)
    n = sum(int(ok[i].sum()) for i in fit)
    ratio = np.float32(n / positives - 1)
    weights = {
        i: (ok[i] * np.where(y[i], ratio, 1.0) * (len(fit) / (2 * (n - positives)))).astype("f")
        for i in fit
    }
    if control_weight != 1:
        for i in fit:
            weights[i][targets[i]["control"]] *= control_weight
    valid = np.concatenate([y[i][ok[i]] for i in stop])
    history = []
    best = -1
    step = 0
    for epoch in range(epochs or (35 if mode == "long" else 10)):
        loss = 0
        for i in rng.permutation(fit):
            step += 1
            batch, grads = gradient(params, x[i], data[i][1], y[i], weights[i], rng)
            loss += batch
            for p, g, m, v in zip(params, grads, means, variances, strict=True):
                m *= 0.9
                m += 0.1 * g
                v *= 0.999
                v += 0.001 * g * g
                if p.ndim > 1:
                    p *= 1 - 1e-5
                p -= 0.001 * (m / (1 - 0.9**step)) / (np.sqrt(v / (1 - 0.999**step)) + 1e-8)
        pred = np.concatenate([forward(params, x[i], data[i][1])[0][ok[i]] for i in stop])
        ap = average_precision_score(valid, pred)
        history.append([float(loss) / len(fit), ap])
        if ap > best:
            best = ap
            saved = [p.copy() for p in params]
            at = epoch
        if epoch - at >= (5 if mode == "long" else 3):
            break
    elapsed = perf_counter() - tic
    path = root / "models" / mode / f"fold-{fold}.npz"
    write_np(
        path,
        version=2 if extra else 1,
        columns=COLUMNS,
        local=[*LOCAL, *extra],
        mode=mode,
        mean=mu,
        std=sd,
        **{f"p{j}": p for j, p in enumerate(saved)},
    )
    sha = digest(path)
    start = perf_counter()
    bundle = load(path, sha, extra)
    cold = perf_counter() - start
    latency = []
    for i in test + VAL:
        start = perf_counter()
        logits, z, _ = forward(saved, concat((data[i][0] - mu) / sd, data[i][1]), data[i][1])
        pred = expit(logits)
        latency.append(perf_counter() - start)
        if i == test[0]:
            got, emb = infer(
                bundle, graph(i), COLUMNS, data[i][0][:, len(LOCAL) :] if extra else None
            )
            np.testing.assert_allclose(got, pred, atol=1e-6)
            np.testing.assert_allclose(emb, z, atol=1e-5)
        require(np.isfinite(pred).all(), "Prediction")
        write_np(
            root / "scores" / mode / f"{fold}-{i}.npz",
            p=pred,
            **({"z": z} if mode == "directed" else {}),
        )
    return dict(
        fold=fold,
        fit=fit,
        stop=stop,
        held=test,
        epoch=at + 1,
        curve=history,
        seconds=elapsed,
        cold=cold,
        latency=np.median(latency),
        peak=psutil.Process().memory_info().peak_wset,
        size=path.stat().st_size,
        sha=sha,
        ratio=ratio,
    )


def run(mode):
    require_audit()
    data = {i: design(graph(i), mode) for i in TRAIN + VAL}
    targets = {i: population(i) for i in TRAIN}
    logs = []
    for fold in range(6):
        record = train(mode, data, targets, fold)
        logs.append(record)
        print(mode, fold, record["epoch"], round(record["seconds"], 2), flush=True)
    save(ROOT / "models" / mode / "manifest.json", logs)
    save(
        REPORT / (mode + ".json"),
        [{k: v for k, v in r.items() if k not in ("fit", "stop", "held", "sha")} for r in logs],
    )


if __name__ == "__main__":
    for m in sys.argv[1:] or MODES:
        run(m)
