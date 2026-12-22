"""Inventory all private artifacts and their trusted upstream releases."""

import importlib.metadata as meta
import platform

from analysis.phase3.common import (
    LOCAL,
    OUT,
    PRIVATE,
    REPORT,
    ROOT,
    SEED,
    SOURCE,
    digest,
    read,
    save,
)
from scripts.pack import checksums


def run():
    versions = {
        name: meta.version(name)
        for name in [
            "numpy",
            "scipy",
            "scikit-learn",
            "joblib",
            "xgboost",
            "psutil",
            "nbclient",
            "nbformat",
            "matplotlib",
            "markdown-it-py",
            "ipykernel",
        ]
    }
    save(
        REPORT / "environment.json",
        dict(python=platform.python_version(), cpu=platform.processor(), versions=versions),
    )
    spec = dict(
        version=1,
        seed=SEED,
        local=LOCAL,
        account=read(REPORT / "search.json")["account"]["columns"],
        heads=read(REPORT / "heads.json")["resources"],
        relations=["self", "incoming", "outgoing", "device", "beneficiary"],
        architecture=dict(
            hidden=[128, 64],
            compact=[64, 32],
            dropout=0.3,
            optimizer="AdamW",
            lr=0.001,
            decay=0.01,
            activation="relu",
            reduction="row mean",
        ),
        operating={
            k: dict(threshold=v["threshold"], logistic=v["coef"])
            for k, v in read(REPORT / "accounts.json").items()
        },
        upstream=[
            digest(p)
            for p in [
                SOURCE / "checksums.json",
                OUT / "checksums.json",
                PRIVATE / "manifest.json",
            ]
        ],
        versions=versions,
    )
    spec["files"] = {k: v for k, v in checksums(ROOT).items() if k != "manifest.json"}
    save(ROOT / "manifest.json", spec)
    print(len(spec["files"]))


if __name__ == "__main__":
    run()
