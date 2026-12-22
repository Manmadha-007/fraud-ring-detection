"""Frozen recent GraphSAGE for point-in-time wallet snapshots, no fitting."""

import hashlib
from datetime import timedelta
from importlib import import_module
from pathlib import Path
from threading import Lock

from ring_review.model import Export
from ring_review.scenarios.records import Snapshot

FOLDS = (
    "6bbf4a543c51b87e35a85b4f95784c3cea26d10df2c07ad8989fe284ef18d63e",
    "0bbdb43025301885d8ec278aa88a1654282320c5b492d2c634a6c1ccafc64e79",
    "97166f5b8c81a83899a16aa6b7343e0d99d653150efbf95a6ced05d03e2fdce3",
    "b89e06c52303369455063cbf01ee53c6ee943128636a842a0ab94bc35f08a848",
    "bd2989b3ba972b54c9ef74eac5148e76de0384b3e596801e7f7aea50a0036654",
    "e0e942f3a1fc0adb81b8851bb0e3f91884099ac28549b9a39402037f067b50bc",
)
VERSION = "P5-recent-six-v1"


def load(bundle: Path) -> Export:
    # Keep optional scientific dependencies outside the mock and replay startup paths.
    np = import_module("numpy")
    graph = import_module("analysis.phase1.graphs")
    sage = import_module("analysis.phase3.sage")
    models = []
    for i, digest in enumerate(FOLDS):
        file = bundle / f"fold-{i}.npz"
        if file.is_symlink() or not file.is_file():
            raise ValueError("Invalid artifact")
        fold = sage.load(file, digest)
        if fold[0] != "recent":
            raise ValueError("Expected temporal encoder")
        models.append(fold)
    guard = Lock()

    def infer(s: Snapshot) -> dict[str, float]:
        # Snapshot has already validated exact availability and endpoint chronology.
        # Project only visible observations to the original minute-resolution feature grid.
        raw = s.model_dump(mode="json")

        def minute(stamp: str) -> str:
            return stamp[:16] + ":00Z"

        raw["cutoff"] = minute(raw["cutoff"])
        for a in raw["accounts"]:
            a["opened_at"] = minute(a["opened_at"])
        start = minute((s.cutoff - timedelta(days=8)).isoformat())
        for key in ("payments", "associations"):
            events = raw[key]
            for event in events:
                for field in ("occurred_at", "available_at", "valid_until"):
                    if field in event:
                        event[field] = minute(event[field])
            raw[key] = [
                e
                for e in events
                if e["occurred_at"] > start
                and ("valid_until" not in e or e["valid_until"] > raw["cutoff"])
            ]
        with guard:
            g, trace = graph.construct(raw)
            scores = np.mean([sage.infer(m, g, graph.COLUMNS)[0] for m in models], axis=0)
            if not np.isfinite(scores).all():
                raise ValueError("Bad prediction")
            return {a: float(v) for a, v in zip(trace["accounts"], scores, strict=True)}

    return Export(VERSION, hashlib.sha256("".join(FOLDS).encode()).hexdigest(), infer)
