"""Explicit feature selection and integrity-checked training-only joins."""

import numpy as np

from analysis.phase1.audit import TARGET, read
from analysis.phase1.graphs import COLUMNS, LOCAL, OUT, WINDOWS
from scripts.pack import digest

LOCAL_COLUMNS = [w + "_" + k for w in WINDOWS for k in LOCAL]
VIEWS = {
    "local": [k for k in LOCAL_COLUMNS if k != "week_plus_day_idle_minutes"],
    "extended": [k for k in COLUMNS if k != "week_plus_day_idle_minutes"],
}


def checked(root, key):
    file = root / key
    if digest(file) != read(root / "checksums.json")[key]:
        raise ValueError("Asset checksum mismatch")
    return file


def load_train(world, view="local"):
    """Return one training graph, its separate target and loss mask."""
    if world not in range(1, 37):
        raise ValueError("Training world required")
    if read(checked(TARGET, "alignment.json"))["graph_digest"] != digest(
        OUT / "checksums.json"
    ):
        raise ValueError("Graph release mismatch")
    if read(checked(OUT, "schema.json"))["columns"] != COLUMNS:
        raise ValueError("Unexpected feature order")
    name = f"world-{world:03}.npz"
    with np.load(checked(OUT, "train/" + name), allow_pickle=False) as disk:
        graph = dict(disk)
    graph["x"] = np.ascontiguousarray(graph["x"][:, [COLUMNS.index(k) for k in VIEWS[view]]])
    with np.load(checked(TARGET, name), allow_pickle=False) as labels:
        mask = labels["eligible"]
        y = labels["core"].astype(np.int64)
        y[~mask] = -1
    return graph, y, mask
