"""Package and replay a trusted account challenger with observed inputs only."""

import joblib
import numpy as np

from analysis.phase1.graphs import construct
from analysis.phase3.candidates import extract
from analysis.phase3.common import (
    COLUMNS,
    FOLDS,
    ROOT,
    SEED,
    VIEWS,
    digest,
    read,
    require,
    save,
)
from analysis.phase3.replay import rank
from analysis.phase3.settlement_features import features
from analysis.phase3.settlement_graph import PRIVATE
from scripts.pack import checksums


def package():
    inventory = checksums(PRIVATE)
    inventory.pop("manifest.json", None)
    save(
        PRIVATE / "manifest.json",
        dict(
            version=1,
            files=inventory,
            folds=FOLDS,
            seed=SEED,
            baseline=digest(ROOT / "manifest.json"),
            graph=dict(mode="recent", control_weight=3, epochs=10),
        ),
    )


def predict(snapshot, variant="limited", rate=0.02):
    require(variant in ("limited", "no_device"), "Invalid account option")
    spec = read(PRIVATE / "manifest.json")

    def checked(name):
        path = PRIVATE / name
        require(digest(path) == spec["files"][name], "Artifact mismatch")
        return path

    cfg = read(checked("stress_policy.json"))
    if variant == "limited":
        names = read(checked("spec.json"))["account"][variant]["columns"]
        path = checked("account-limited.joblib")
    else:
        names = cfg["no_device"]
        path = checked("no_device.joblib")
    cutoff = cfg["thresholds"][variant][str(rate)]
    g, trace = construct(snapshot)
    rows = extract(snapshot)["records"]
    if rows:
        x, cols, _, _ = features(g, trace["accounts"], rows)
        values = x[:, [cols.index(name) for name in names]]
    else:
        values = np.zeros((len(g["x"]), len(names)), dtype="f")
        for j, name in enumerate(names):
            if name in VIEWS["extended"]:
                values[:, j] = g["x"][:, COLUMNS.index(name)]
    p = joblib.load(path).predict_proba(values)[:, 1].astype(float)
    require(np.isfinite(p).all(), "Invalid score")
    return p, g["active"] & (p >= cutoff), rank(rows, trace["accounts"], p)


if __name__ == "__main__":
    package()
