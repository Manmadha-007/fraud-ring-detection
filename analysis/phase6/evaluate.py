"""Separate development-only prefix evaluation. No truth enters the scorer."""

import numpy as np

from analysis.phase1.audit import labels
from analysis.phase2.metrics import counts, skill, top
from analysis.phase2.rings import judge
from analysis.phase3.candidates import restore
from analysis.phase6.score import (
    BASE,
    MODELS,
    OUT,
    SOURCE,
    WORLDS,
    D,
    checked,
    encode,
    engine,
    read,
    sha,
)


def run(i):
    d = read(BASE / f"{i}.json")
    ref = read(D / f"{i}.json")
    t = read(checked(SOURCE, "truth/" + engine.key(i)))
    active = np.array(ref["active"])
    ids = np.array(ref["accounts"])
    y, _ = labels(ids, active, t["episodes"])
    eligible = y["eligible"][active]
    positive = y["core"][active]
    benign = set(ids[active][~positive])
    groups = {k: set(v) & benign for k, v in t["benign_cohorts"].items()}
    rows = list(map(restore, ref["rows"]))
    out = {}
    for k, ix in d["queues"].items():
        levels = []
        for n in range(len(ix) + 1):
            picks = [rows[j] for j in ix[:n]]
            v = judge(picks, t["episodes"], benign, set(), k == "hub_profile")
            people = {a for p in picks for a in p.core}
            levels.append(
                dict(
                    hits=v["hits"],
                    truth=v["truth"],
                    benign=v["innocent"],
                    cohorts={name: len(people & s) for name, s in groups.items()},
                    families={
                        f: [v[f], v[f + "_truth"]] for f in ["relay", "cycle", "distribution"]
                    },
                )
            )
        out[k] = levels
    accounts = {}
    for k in MODELS:
        p = np.array(ref["individual"][k])
        flags = top(p, np.zeros(len(p)), 150)
        accounts[k] = dict(
            **skill(positive[eligible], p[eligible]),
            **counts(positive[eligible], flags[eligible]),
            settlement=len(set(ids[active][flags]) & groups["settlement"]),
        )
    return dict(levels=out, accounts=accounts)


if __name__ == "__main__":
    stats = read(BASE / "performance.json")
    audit = read(OUT / "audit.json")
    manifest = dict(version=audit["hashes"]["freeze"], worlds={}, benchmark={})
    for i in WORLDS:
        raw = encode(run(i))
        (BASE / f"{i}.metrics").write_bytes(raw)
        manifest["worlds"][str(i)] = {
            "evaluation": sha(raw),
            "digest": stats["worlds"][str(i)]["digest"],
        }
    for k in ["test", "shift"]:
        data = read(OUT / (k + ".json"))
        manifest["benchmark"][k] = {
            m: {j: data["accounts"][m][j] for j in ["ap", "matched", "roc"]} for m in MODELS
        }
    (BASE / "registry.json").write_bytes(encode(manifest))
    print(sha(encode(manifest)))
