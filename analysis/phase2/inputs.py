"""Explicit split boundary. No reserved label paths are constructed."""

from collections import Counter

import numpy as np

from analysis.phase1.audit import TARGET, labels, read
from analysis.phase1.graphs import COLUMNS, OUT, SOURCE
from analysis.phase1.loader import VIEWS, checked, load_train
from scripts.pack import DATA, REPO, checksums, digest, dump

PRIVATE = DATA / "phase2"
REPORT = REPO / "reports/phase2"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def allowed(i):
    require(i in range(1, 49), "Reserved or invalid world")
    return ("train" if i <= 36 else "validation") + f"/world-{i:03}.json"


def save(path, obj):
    import json

    dump(path, json.loads(json.dumps(obj, default=lambda v: v.tolist(), allow_nan=False)))


def population(i):
    key = allowed(i)
    graph, trace = OUT / (key[:-5] + ".npz"), read(checked(OUT, key))
    checked(OUT, key[:-5] + ".npz")
    with np.load(graph, allow_pickle=False) as z:
        x, active = z["x"], z["active"]
    ids = np.array(trace["accounts"])
    t = read(checked(SOURCE, "truth/" + key))
    y, stats = labels(ids, active, t["episodes"])
    if i <= 36:
        g, original, mask = load_train(i, "extended")
        require(
            np.array_equal(mask, y["eligible"])
            and np.array_equal(original[mask], y["core"][mask]),
            "Mask",
        )
        require(
            np.array_equal(x[:, [COLUMNS.index(c) for c in VIEWS["extended"]]], g["x"]),
            "Alignment",
        )
    return dict(
        x=x[active],
        account=ids[active],
        world=np.full(active.sum(), i),
        y=y["core"][active].astype(int),
        eligible=y["eligible"][active],
    ), stats


def collect(split):
    require(split in ("train", "validation"), "Unknown split")
    stats = Counter()
    pieces = []
    for i in range(1, 37) if split == "train" else range(37, 49):
        item, c = population(i)
        pieces.append(item)
        stats.update(c)
    d = {k: np.concatenate([p[k] for p in pieces]) for k in pieces[0]}
    require(
        len(set(d["account"])) == len(d["y"]) and np.isfinite(d["x"]).all(),
        "Duplicate ID or nonfinite",
    )
    if split == "train":
        require(
            [
                len(d["y"]),
                stats["positive"],
                stats["negative"],
                stats["relay"],
                stats["cycle"],
                stats["distribution"],
            ]
            == [135904, 2739, 132578, 1958, 621, 160],
            "Population changed",
        )
    return d, stats


def check():
    for folder in [OUT, TARGET]:
        require(checksums(folder) == read(folder / "checksums.json"), "Array hashes")
    schema = read(OUT / "schema.json")
    require(
        schema["columns"] == COLUMNS
        and [len(COLUMNS), len(VIEWS["local"]), len(VIEWS["extended"])] == [26, 17, 25],
        "Schema",
    )
    expected = ["train"] * 36 + ["validation"] * 12 + ["test"] * 12 + ["shift"] * 6
    require([m["split"] for m in schema["worlds"]] == expected, "Splits")
    accounts = set()
    inv = Counter()
    for i, m in enumerate(schema["worlds"], 1):
        key = m["split"] + "/" + m["name"]
        require(
            m["name"] == f"world-{i:03}"
            and digest(SOURCE / ("observed/" + key + ".json")) == m["source"],
            "Source mismatch",
        )
        ids = read(OUT / (key + ".json"))["accounts"]
        require(len(set(ids)) == 6000 and accounts.isdisjoint(ids), "Account split")
        accounts.update(ids)
        with np.load(OUT / (key + ".npz")) as g:
            require(g["x"].shape == (6000, 26) and np.isfinite(g["x"]).all(), "X")
            inv.update(
                dict(
                    worlds=1,
                    accounts=len(ids),
                    payments=len(g["edge_age"]) + len(g["exit_age"]),
                    links=len(g["device_age"]) + len(g["beneficiary_age"]),
                )
            )
    require(list(inv.values()) == [66, 396000, 3679412, 1037900], "Inventory")
    _, stats = collect("train")
    print(inv, stats, flush=True)
    save(
        PRIVATE / "verified.json",
        dict(
            inventory=inv,
            training=stats,
            hashes=[digest(p / "checksums.json") for p in [SOURCE, OUT, TARGET]],
        ),
    )


if __name__ == "__main__":
    check()
