"""Inventory the private model release and export aggregate comparison tables."""

import csv
import importlib.metadata
import platform

import joblib
import numpy as np

from analysis.phase2.inputs import PRIVATE, REPORT, VIEWS, read, require, save
from analysis.phase2.train import CONFIGS, SEED
from scripts.pack import digest


def export(path, rows):
    with (REPORT / path).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run():
    metrics = read(REPORT / "metrics.json")
    extras = read(REPORT / "diagnostics.json")
    rows = []
    cases = []
    manifest = {}
    ys = np.load(PRIVATE / "validation_targets.npz")
    ok = ys["eligible"]
    for k, r in metrics["results"].items():
        view, kind, policy = k.split("_")
        with np.load(PRIVATE / (view + "_validation.npz")) as p:
            raw = p[kind + "_" + policy][ok]
        if "calibration" in r:
            logit, iso = joblib.load(PRIVATE / (k + "_cal.joblib"))
            for method, s in [
                ("raw", raw),
                ("sigmoid", logit.predict_proba(raw[:, None])[:, 1]),
                ("isotonic", iso.predict(raw)),
            ]:
                np.testing.assert_allclose(
                    np.mean((ys["y"][ok] - s) ** 2), r["calibration"][method]["brier"]
                )
        row = {
            "experiment": k,
            "view": view,
            "model": kind,
            "policy": policy,
            **{
                n: r[n]
                for n in (
                    "threshold",
                    "ap",
                    "pr",
                    "roc",
                    "acc",
                    "balanced",
                    "precision",
                    "recall",
                    "f1",
                    "f2",
                    "mcc",
                    "specificity",
                    "fpr",
                    "fnr",
                    "tp",
                    "fp",
                    "fn",
                    "tn",
                    "fp1000",
                    "alerts",
                    "flagged",
                )
            },
            **{"original_" + n: v for n, v in r["full"].items()},
            **{"cv_" + n: v for n, v in r["cv"].items()},
            "fold_mean": np.mean(r["fold"]),
            "fold_sd": np.std(r["fold"]),
            "world_sd": np.std(r["world_ap"]),
            **{
                "brier_" + n: r.get("calibration", {}).get(n, {}).get("brier", "")
                for n in ["raw", "sigmoid", "isotonic"]
            },
            "peak_bytes": r["peak"],
            "cv_seconds": r["cv_seconds"],
            **{n: r["timing"][n] for n in ("fit", "mining", "infer", "trees", "bytes")},
        }
        for budget, v in (r["budget"] | {"100": extras["budget"][k]}).items():
            for name in ["precision", "recall", "alerts", "fp"]:
                row[name + "_at_" + budget] = v[name]
        for group, (hit, total) in r["groups"].items():
            row[group + "_flagged"] = hit
            row[group + "_n"] = total
        for policy, v in r["policies"].items():
            cases.append(dict(experiment=k, operating_point=policy, **v))
        rows.append(row)
        manifest[k] = dict(
            view=view,
            score="negative score_samples" if kind == "iso" else "raw probability",
            file=k + ".joblib",
            oof=view + "_oof.npz",
            column="_".join(k.split("_")[1:]),
        )
    export("comparison.csv", rows)
    export("thresholds.csv", cases)
    rings = read(REPORT / "rings.json")["validation"]
    export("groups.csv", [dict(method=k, **v) for k, v in rings.items()])
    versions = {
        k: importlib.metadata.version(k)
        for k in (
            "numpy",
            "scipy",
            "scikit-learn",
            "xgboost",
            "joblib",
            "threadpoolctl",
            "psutil",
        )
    }
    release = dict(
        version="phase2-r1",
        python=platform.python_version(),
        packages=versions,
        seed=SEED,
        features=VIEWS,
        models=manifest,
        candidates=CONFIGS,
        folds={str(i): (i - 1) // 6 for i in range(1, 37)},
        source=read(PRIVATE / "verified.json"),
        validation=list(range(37, 49)),
    )
    files = {
        p.name: digest(p)
        for p in PRIVATE.iterdir()
        if p.is_file() and p.name != "manifest.json"
    }
    require(len(manifest) == 29 and len(files) >= 60, "Incomplete release")
    save(PRIVATE / "manifest.json", dict(release, sha256=files))
    print(versions, len(files))
    save(
        REPORT / "environment.json",
        dict(python=release["python"], versions=versions, seed=SEED),
    )


if __name__ == "__main__":
    run()
