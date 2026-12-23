"""Rebuild the aggregate score table offline from the pinned development replays."""

import json
from pathlib import Path

import numpy as np

from analysis.phase1.audit import labels, read
from analysis.phase1.graphs import SOURCE
from analysis.phase1.loader import checked
from ring_review.adapter import load
from ring_review.model import GraphSAGEProvider
from ring_review.scenarios.records import Snapshot
from scripts.pack import REPO, digest


def verified(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Unverified input: {path.name}")
    return read(path)


def build():
    root = REPO / "data/phase5"
    audit = read(REPO / "reports/phase5/audit.json")["hashes"]
    manifest = verified(root / "freeze.json", audit["freeze"])
    verified(
        SOURCE / "checksums.json", manifest["files"]["data/relay-v3-refined/checksums.json"]
    )
    hashes = verified(root / "validation.json", audit["validation"])["files"]
    model = GraphSAGEProvider(REPO / "models/graphsage", load)
    samples = []
    for world in (37, 38, 39):
        name = f"{world}.json"
        ref = verified(root / name, hashes[name])
        key = f"validation/world-{world:03}.json"
        snap = Snapshot.model_validate_json(checked(SOURCE, "observed/" + key).read_bytes())
        scores = model.predict(snap)
        ids, active = np.array(ref["accounts"]), np.array(ref["active"])
        actual = np.array([scores[k] for k in ids[active]])
        np.testing.assert_allclose(actual, ref["individual"]["recent"], atol=1e-6, rtol=0)
        baseline = np.array(ref["individual"]["local"])
        # Outcomes join only after both models' predictions are fixed.
        truth = read(checked(SOURCE, "truth/" + key))
        y, _ = labels(ids, active, truth["episodes"])
        eligible = y["eligible"][active]
        samples.append(np.column_stack((y["core"][active], actual, baseline))[eligible])
    rows = np.vstack(samples)
    if not np.isfinite(rows).all() or rows.min() < 0 or rows.max() > 1:
        raise ValueError("Invalid evaluation rows")
    positives = rows[:, 0].astype(bool)
    result = dict(
        version=model.info.version,
        artifact_digest=model.info.artifact_digest,
        dataset="Refined Relay-v3 · Worlds 037-039",
        split="validation",
        accounts=len(rows),
        positives=int(positives.sum()),
        thresholds=[],
    )
    for threshold in range(101):
        counts = []
        for score in rows[:, 1:].T:
            selected = score * 100 >= threshold
            counts.extend([int((selected & positives).sum()), int(selected.sum())])
        result["thresholds"].append(counts)
    return result


if __name__ == "__main__":
    table = build()
    Path("ring_review/account_metrics.json").write_text(
        json.dumps(table, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(table["accounts"], table["positives"], table["thresholds"][50])
