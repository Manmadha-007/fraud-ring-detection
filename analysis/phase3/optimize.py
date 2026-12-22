"""Train-only search for observed motif features and review-efficient ranking."""

from time import perf_counter

import joblib
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score
from xgboost import XGBClassifier

from analysis.discovery.evaluate import match
from analysis.phase2.inputs import collect
from analysis.phase3.candidates import restore
from analysis.phase3.common import (
    COLUMNS,
    FOLDS,
    REPORT,
    ROOT,
    SEED,
    SOURCE,
    TRAIN,
    VAL,
    VIEWS,
    allowed,
    graph,
    read,
    require,
    require_audit,
    save,
)
from analysis.phase3.heads import group_matrix, proposal_rows, score_head


def project(n, rows, names):
    # Max across proposals per account, with separate membership counts per family.
    x = np.zeros((n, 3 + len(names)), dtype="f")
    for r in rows:
        idx = r["nodes"]
        x[idx, ["relay", "cycle", "distribution"].index(r["family"])] += 1
        x[idx, 3:] = np.maximum(x[idx, 3:], [r["features"][k] for k in names])
    return x


def run():
    require_audit()
    log = {}
    for task in ("candidate", "account"):
        start = perf_counter()
        all_rows = {}
        targets = {}

        def inputs(worlds, subset, task=task, all_rows=all_rows, targets=targets):
            by = {i: proposal_rows(i) for i in worlds}
            names = sorted(by[worlds[0]][0]["features"])
            if task == "candidate":
                all_rows.update(by)
                rows = [r for i in worlds for r in by[i]]
                w = np.array([i for i in worlds for _ in by[i]])
                states = []
                for i in worlds:
                    tab = read(ROOT / "labels" / f"{i}.json")
                    states.extend(tab[r["key"]] for r in by[i])
                    if i in TRAIN:
                        targets[i] = read(SOURCE / "truth" / allowed(i))["episodes"]
                return (
                    group_matrix(rows, names),
                    np.array(states) == "positive",
                    w,
                    np.array(states) != "ambiguous",
                    names,
                )
            d, _ = collect(subset)
            names.remove("financial_net")
            local = VIEWS["extended"]
            arr = []
            for i in worlds:
                g = graph(i)
                arr.append(
                    project(len(g["x"]), by[i] + proposal_rows(i, True), names)[g["active"]]
                )
            x = np.column_stack([d["x"][:, [COLUMNS.index(k) for k in local]], np.vstack(arr)])
            return (
                x,
                d["y"],
                d["world"],
                d["eligible"],
                [*local, "relay_count", "cycle_count", "distribution_count", *names],
            )

        x, y, w, a, cols = inputs(TRAIN, "train")
        results = []
        best = -1
        for depth, trees, child in [
            (2, 60, 10),
            (3, 120, 5),
            (4, 80, 20),
            (2, 200, 3),
            (5, 140, 8),
            (3, 40, 20),
        ]:
            kw = dict(
                max_depth=depth,
                n_estimators=trees,
                min_child_weight=child,
                learning_rate=0.07,
                subsample=0.85,
                colsample_bytree=0.85,
                reg_lambda=5,
                n_jobs=3,
                random_state=SEED,
            )
            s = np.full(len(w), np.nan)
            for hold in FOLDS:
                v = np.isin(w, hold)
                fit = ~v & a
                m = XGBClassifier(**kw).fit(x[fit], y[fit])
                s[v] = score_head(m, x[v])
            require(np.isfinite(s).all(), "Missing OOF")
            ap = average_precision_score(y[a], s[a])
            obj = ap
            rec = dict(config=kw, ap=ap)
            if task == "candidate":
                hits = [0, 0]
                for i in TRAIN:
                    order = [restore(r) for r in all_rows[i]]
                    order = [
                        order[j]
                        for j in sorted(
                            range(len(order)),
                            key=lambda j, i=i, order=order: (-s[w == i][j], order[j].trace),
                        )
                    ]
                    for j, k in enumerate([10, 25]):
                        hits[j] += len(match(order[:k], targets[i], False))
                rec["hits"] = hits
                obj = sum(hits) + ap
            results.append(rec)
            if obj > best:
                best = obj
                selected = kw
                oof = s
        m = XGBClassifier(**selected).fit(x[a], y[a])
        elapsed = perf_counter() - start
        path = ROOT / (task + ".joblib")
        joblib.dump(m, path)
        xx, yy, ww, aa, names = inputs(VAL, "validation")
        require(names == cols, "Feature order")
        tic = perf_counter()
        p = score_head(m, xx)
        latency = perf_counter() - tic
        np.testing.assert_allclose(p, score_head(joblib.load(path), xx))
        if task == "candidate":
            keys = np.array([r["key"] for i in VAL for r in all_rows[i]])
            c = np.array(
                [
                    read(ROOT / "labels" / f"{i}.json")[r["key"]] in ("control", "positive")
                    for i in VAL
                    for r in all_rows[i]
                ]
            )
            controls = roc_auc_score(yy[c], p[c])
        else:
            keys = collect("validation")[0]["account"]
            controls = None
        np.savez(ROOT / (task + ".npz"), keys=keys, p=p, oof=oof, world=w, validation=ww)
        log[task] = dict(
            search=results,
            choice=selected,
            columns=cols,
            seconds=elapsed,
            latency=latency,
            size=path.stat().st_size,
            ap=average_precision_score(yy[aa], p[aa]),
            auc=roc_auc_score(yy[aa], p[aa]),
            controls=controls,
            importance=m.feature_importances_,
        )
        print(task, selected, log[task]["ap"], flush=True)
    save(REPORT / "search.json", log)


if __name__ == "__main__":
    run()
