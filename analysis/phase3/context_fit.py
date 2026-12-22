"""Controlled profile and horizon ablations. Same XGBoost presets as Phase 3."""

from time import perf_counter

import joblib
import numpy as np
from xgboost import XGBClassifier

from analysis.phase2.inputs import collect
from analysis.phase3.common import FOLDS, REPORT, ROOT, TRAIN, VAL, read, require, save
from analysis.phase3.context_features import OUT, PRIOR, PRIVATE
from analysis.phase3.heads import model, score_head

VARIANTS = {
    "short": (7, ("hist_", "biz_")),
    "history": (29, ("hist_",)),
    "business": (29, ("biz_",)),
    "combined": (29, ("hist_", "biz_")),
    "continuity": (
        29,
        (
            "hist_common",
            "hist_seen",
            "hist_weekly",
            "hist_oldest",
            "biz_returning",
            "biz_recurring_payees",
        ),
    ),
}


def select_matrix(item, task, base, days, prefixes):
    names = list(item[task + "_cols"])
    extra = list(item[task + "_extra"])
    added = [c for c in extra if c.startswith(prefixes)]
    cols = [*base, *added]
    require(len(set(cols)) == len(cols), "Column collision")
    matrix = np.column_stack(
        [
            item[task][:, [names.index(k) for k in base]],
            item[f"{task}{days}"][:, [extra.index(k) for k in added]],
        ]
    )
    return matrix, cols


def load_data(worlds):
    training = worlds == TRAIN
    require(training or worlds == VAL, "Split")
    d, _ = collect("train" if training else "validation")
    fields = {}
    labels = []
    for i in worlds:
        with np.load(PRIVATE / f"{i}.npz") as z:
            item = dict(z)
        np.testing.assert_array_equal(item["ids"], d["account"][d["world"] == i])
        tab = read(ROOT / "labels" / f"{i}.json")
        labels.extend(tab[k] for k in item["keys"])
        item["world"] = np.full(len(item["keys"]), i)
        for k, v in item.items():
            if k.endswith(("_cols", "_extra")):
                if k in fields:
                    np.testing.assert_array_equal(fields[k], v)
                fields[k] = v
            else:
                fields.setdefault(k, []).append(v)
    rows = {k: np.concatenate(v) if isinstance(v, list) else v for k, v in fields.items()}
    labels = np.array(labels)
    return rows, dict(
        account=(d["y"], d["eligible"], d["world"], d["account"]),
        group=(
            (labels == "positive").astype(int),
            labels != "ambiguous",
            rows["world"],
            rows["keys"],
        ),
    )


def run():
    require((OUT / "coverage.json").is_file(), "Run profile extraction")
    data, targets = load_data(TRAIN)
    schema = {}
    for task in ["group", "account"]:
        y, eligible, w, keys = targets[task]
        base = (
            read(PRIOR / "stress_policy.json")["no_device"]
            if task == "account"
            else read(PRIOR / "spec.json")["group"]["context"]["columns"]
        )
        scores = {}
        schema[task] = {}
        for name, (days, prefixes) in VARIANTS.items():
            x, cols = select_matrix(data, task, base, days, prefixes)
            p = np.full(len(w), np.nan)
            start = perf_counter()
            for held in [*FOLDS, ()]:
                test = np.isin(w, held)
                fit = eligible & ~test
                clf = (
                    XGBClassifier(**read(REPORT / "search.json")["account"]["choice"])
                    if task == "account"
                    else model("xgb")
                )
                clf.fit(x[fit], y[fit])
                if held:
                    p[test] = score_head(clf, x[test])
            require(np.isfinite(p).all(), "OOF coverage")
            path = PRIVATE / f"{task}-{name}.joblib"
            joblib.dump(clf, path)
            np.testing.assert_allclose(
                score_head(clf, x[:155]), score_head(joblib.load(path), x[:155])
            )
            schema[task][name] = dict(
                base=base,
                columns=cols,
                days=days,
                prefixes=prefixes,
                seconds=perf_counter() - start,
                size=path.stat().st_size,
            )
            scores[name] = p
            print(task, name, len(cols), round(perf_counter() - start, 1), flush=True)
        np.savez(PRIVATE / f"{task}-oof.npz", world=w, keys=keys, **scores)
    save(PRIVATE / "schema.json", schema)
    val, targets = load_data(VAL)
    for task, models in schema.items():
        _, _, w, keys = targets[task]
        scores = {}
        for k, cfg in models.items():
            x, cols = select_matrix(val, task, cfg["base"], cfg["days"], cfg["prefixes"])
            require(cols == cfg["columns"], "Schema change")
            scores[k] = score_head(joblib.load(PRIVATE / f"{task}-{k}.joblib"), x)
        np.savez(PRIVATE / f"{task}-validation.npz", world=w, keys=keys, **scores)


if __name__ == "__main__":
    run()
