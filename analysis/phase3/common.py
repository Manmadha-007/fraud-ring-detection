"""Frozen boundaries for offline Phase 3 experiments."""

from pathlib import Path

import numpy as np

from analysis.phase1.loader import checked
from analysis.phase2.inputs import (
    COLUMNS,
    DATA,
    OUT,
    PRIVATE,
    REPO,
    SOURCE,
    VIEWS,
    allowed,
    read,
    require,
    save,
)
from scripts.pack import digest

ROOT = DATA / "phase3"
REPORT = REPO / "reports/phase3"
SEED = 3089
TRAIN = tuple(range(1, 37))
VAL = tuple(range(37, 49))
FOLDS = [tuple(range(i, i + 6)) for i in range(1, 37, 6)]
LOCAL = VIEWS["local"]


def graph(i):
    path = Path(allowed(i)).with_suffix(".npz").as_posix()
    with np.load(checked(OUT, path)) as data:
        return dict(data)


def split(fold):
    require(fold in range(6), "fold")
    held = FOLDS[fold]
    stop = FOLDS[(fold + 1) % 6]
    return tuple(i for i in TRAIN if i not in held + stop), stop, held


def population(i):
    allowed(i)
    with np.load(ROOT / "labels" / f"{i}.npz") as a:
        return dict(a)


def write_np(path, **fields):
    path.parent.mkdir(exist_ok=True, parents=True)
    np.savez(path, **fields)


def require_audit():
    m = read(REPORT / "audit.json")
    require(
        m["manifest"] == digest(PRIVATE / "manifest.json") and m["train"]["positive"] == 2739,
        "Run audit",
    )


__all__ = [
    "COLUMNS",
    "DATA",
    "OUT",
    "PRIVATE",
    "REPO",
    "SOURCE",
    "VIEWS",
    "allowed",
    "read",
    "require",
    "save",
]
