"""Frozen models on earlier training populations. No pooling across releases."""

import sys

import joblib
import numpy as np

from analysis.phase1.audit import labels
from analysis.phase1.graphs import construct
from analysis.phase1.loader import checked
from analysis.phase2.inputs import (
    COLUMNS,
    DATA,
    PRIVATE,
    REPO,
    REPORT,
    VIEWS,
    read,
    require,
    save,
)
from analysis.phase2.metrics import counts, skill
from analysis.phase2.train import scores


def cache(version, root, count):
    x = []
    y = []
    files = sorted((root / "observed/train").glob("world-*.json"))
    require(len(files) == count, "Transfer population mismatch")
    for path in files:
        key = "train/" + path.name
        graph, trace = construct(read(checked(root, "observed/" + key)))
        truth = read(checked(root, "truth/" + key))
        target, _ = labels(trace["accounts"], graph["active"], truth["episodes"])
        keep = target["eligible"]
        x.append(graph["x"][keep])
        y.append(target["core"][keep].astype(int))
    np.savez(PRIVATE / (version + ".npz"), x=np.vstack(x), y=np.concatenate(y))
    print(version, len(np.concatenate(y)), flush=True)


def run():
    prev = read(REPO / "reports/eda-v3/summary.json")
    reference = read(REPO / "reports/phase1/summary.json")["reference"]
    ibm = {k: {s: v[s] for s in ("all_rows", "positives")} for k, v in prev["ibm"].items()}
    m = read(REPORT / "metrics.json")
    results = {}
    for version in ("v2", "v3"):
        with np.load(PRIVATE / (version + ".npz")) as data:
            x, y = data["x"], data["y"]
        r = dict(n=len(y), positives=int(y.sum()), models={})
        for k in m["keys"]:
            matrix = x[:, [COLUMNS.index(c) for c in VIEWS[k.split("_")[0]]]]
            p = scores(joblib.load(PRIVATE / (k + ".joblib")), matrix)
            r["models"][k] = skill(y, p) | counts(y, p >= m["results"][k]["threshold"])
        results[version] = r
    save(REPORT / "transfer.json", dict(reference=reference, ibm=ibm, results=results))


if __name__ == "__main__":
    if "--prepare" in sys.argv:
        cache("v2", DATA / "relay-v2-revision", 48)
        cache("v3", DATA / "relay-v3", 36)
    else:
        run()
