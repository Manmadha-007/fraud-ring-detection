"""Observed historical replay of the research models. Only trusted local model files."""

import joblib
import numpy as np

from analysis.phase1.graphs import construct
from analysis.phase3.candidates import extract
from analysis.phase3.common import COLUMNS, FOLDS, ROOT, SEED, digest, read, require, save
from analysis.phase3.context_features import PRIOR, PRIVATE, build, ledger, profile
from analysis.phase3.context_fit import select_matrix
from analysis.phase3.heads import score_head
from analysis.phase3.sage import infer, load
from scripts.pack import checksums


def package():
    files = checksums(PRIVATE)
    files.pop("manifest.json", None)
    save(
        PRIVATE / "manifest.json",
        dict(
            files=files,
            version=1,
            seed=SEED,
            folds=FOLDS,
            upstream=[digest(p / "manifest.json") for p in (ROOT, PRIOR)],
        ),
    )


def predict(snap, history, model="combined"):
    spec = read(PRIVATE / "manifest.json")

    def checked(key):
        path = PRIVATE / key
        require(spec["files"][key] == digest(path), "Artifact drift")
        return path

    schema = read(checked("schema.json"))
    g, _ = construct(snap)
    rows = extract(snap)["records"]
    data = build(g, snap, history, rows)
    outputs = {}
    for task in ("account", "group"):
        cfg = schema[task][model]
        x, cols = select_matrix(data, task, cfg["base"], cfg["days"], tuple(cfg["prefixes"]))
        require(cols == cfg["columns"], "Schema")
        outputs[task] = score_head(joblib.load(checked(f"{task}-{model}.joblib")), x)
    events, ids = ledger(snap, history)
    a, names, _, _ = profile(events, ids, rows, 29)
    probs = []
    for j in range(6):
        key = f"models/recent/fold-{j}.npz"
        bundle = load(PRIVATE / key, spec["files"][key], names[:21])
        probs.append(infer(bundle, g, COLUMNS, a[:, :21].astype("f"))[0][g["active"]])
    return dict(
        outputs,
        profile_graph=np.mean(probs, axis=0, dtype=float),
        ids=data["ids"],
        keys=data["keys"],
    )


if __name__ == "__main__":
    package()
