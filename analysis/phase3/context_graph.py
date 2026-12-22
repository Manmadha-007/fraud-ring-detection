"""Temporal GraphSAGE, unchanged graph and schedule, additional 29-day node profiles."""

import numpy as np

from analysis.phase3.common import TRAIN, VAL, graph, population, save
from analysis.phase3.context_features import PRIVATE
from analysis.phase3.learn import train
from analysis.phase3.sage import design


def run():
    data = {}
    for i in TRAIN + VAL:
        x, ops = design(graph(i), "recent")
        with np.load(PRIVATE / f"nodes-{i}.npz") as z:
            if i == 1:
                names = z["names"].tolist()
            np.testing.assert_array_equal(names, z["names"])
            data[i] = np.column_stack([x, z["x"]]), ops
    logs = []
    t = {i: population(i) for i in TRAIN}
    for j in range(6):
        r = train("recent", data, t, j, root=PRIVATE, extra=names)
        logs.append(r)
        print(j, r["epoch"], r["seconds"], flush=True)
    save(PRIVATE / "models/recent/manifest.json", logs)


if __name__ == "__main__":
    run()
