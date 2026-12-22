"""Public aggregates and pseudonymous development example, never raw case IDs."""

from analysis.phase3.candidates import extract
from analysis.phase6.score import (
    BASE,
    OUT,
    SOURCE,
    WORLDS,
    checked,
    encode,
    engine,
    read,
    verify,
)


def main():
    out = OUT.parent / "phase6"
    result = {"freeze": verify(), "runtime": read(BASE / "performance.json"), "workload": {}}
    for i in WORLDS:
        d = read(BASE / f"{i}.json")
        m = read(BASE / f"{i}.metrics")
        z = {}
        for k, indices in d["queues"].items():
            scores = [d["cases"][j]["scores"][k.removeprefix("hub_")] for j in indices]
            z[k] = []
            for cap in (5, 10, 25, 50, 100):
                n = min(cap, len(scores))
                v = m["levels"][k][n]
                z[k].append(
                    dict(
                        cap=cap,
                        n=n,
                        hits=v["hits"],
                        truth=v["truth"],
                        benign=v["benign"],
                        settlement=v["cohorts"]["settlement"],
                        families=v["families"],
                    )
                )
        result["workload"][i] = dict(
            queues=z, accounts=m["accounts"], active=d["active"], payments=d["payments"]
        )
    d = read(BASE / "37.json")
    c = d["cases"][d["queues"]["profile"][0]]
    names = {v: f"A{i + 1}" for i, v in enumerate(c["core"])}
    names.update({v: f"C{i + 1}" for i, v in enumerate(c["context"])})
    names[None] = "Exit"
    result["example"] = dict(
        score=c["scores"]["profile"],
        hub=names[c["hub"]],
        members={names[k]: v["profile"] for k, v in c["accounts"].items()},
        events=[
            [
                e["occurred_at"],
                names[e["sender"]],
                names[e["receiver"]],
                e["amount_paise"] / 100,
            ]
            for e in c["transactions"]
        ],
    )
    snap = read(checked(SOURCE, "observed/" + engine.key(37)))
    snap["payments"] = [e for e in snap["payments"] if e["id"] != c["transactions"][0]["id"]]
    if any(v["key"] == c["id"] for v in extract(snap)["records"]):
        raise ValueError("Unchanged witness")
    result["witness_removed"] = True
    (out / "summary.json").write_bytes(encode(result))


if __name__ == "__main__":
    main()
