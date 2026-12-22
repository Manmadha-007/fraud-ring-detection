"""Extra temporal GraphSAGE fit with role-matched negative weighting."""

from analysis.phase3.common import (
    REPORT,
    ROOT,
    TRAIN,
    VAL,
    digest,
    graph,
    population,
    read,
    require,
    require_audit,
    save,
)
from analysis.phase3.learn import train
from analysis.phase3.sage import design

PRIVATE = ROOT.parent / "phase3-settlement"
OUT = REPORT / "settlement"


def verify():
    require_audit()
    for k, v in read(ROOT / "manifest.json")["files"].items():
        require(digest(ROOT / k) == v, "Phase 3 drift")
    PRIVATE.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    print("Verified Phase 3", flush=True)


def run():
    verify()
    data = {i: design(graph(i), "recent") for i in TRAIN + VAL}
    targets = {i: population(i) for i in TRAIN}
    logs = []
    for j in range(6):
        r = train("recent", data, targets, j, root=PRIVATE, control_weight=3.0, epochs=10)
        logs.append(r)
        print(j, r["epoch"], r["seconds"], flush=True)
    save(PRIVATE / "models/recent/manifest.json", logs)


if __name__ == "__main__":
    run()
