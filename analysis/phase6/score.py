"""Trusted development-only inference worker. No outcome access."""

import gzip
import hashlib
import json
import sys
from collections import defaultdict
from time import perf_counter

import numpy as np
import psutil

from analysis.phase1.loader import checked
from analysis.phase5 import inference as engine
from analysis.phase5.freeze import (
    CT,
    OUT,
    PRIOR,
    PRIVATE,
    REPO,
    ROOT,
    SOURCE,
    D,
    P,
    digest,
    read,
    require,
)
from analysis.phase6.source import source_matches

BASE = REPO / "data/phase6"
WORLDS = (37, 38, 39)
MODELS = ["profile", "weighted", "logistic", "extended", "device_free"]


def encode(d):
    return json.dumps(
        d, default=lambda x: x.tolist(), allow_nan=False, sort_keys=True, separators=(",", ":")
    ).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def verify():
    audit = read(OUT / "audit.json")
    for k in ["freeze", "validation"]:
        require(digest(D / (k + ".json")) == audit["hashes"][k], "freeze")
    files = read(D / "freeze.json")["files"]
    for r in (PRIVATE, ROOT, CT, PRIOR, P):
        p = r / "manifest.json"
        require(digest(p) == files[p.relative_to(REPO).as_posix()], "manifest")
        for name, h in read(p)["sha256" if r == PRIVATE else "files"].items():
            item = (r / name).resolve()
            require(item.is_relative_to(r.resolve()) and digest(item) == h, "artifact")
    require(
        digest(SOURCE / "checksums.json")
        == files[(SOURCE / "checksums.json").relative_to(REPO).as_posix()],
        "release",
    )
    for name, h in files.items():
        if name.endswith(".py"):
            require(source_matches((REPO / name).read_bytes(), h), "source drift")
    return audit["hashes"]["freeze"]


def package(i, s, d, version):
    ids = np.array(d["accounts"])[d["active"]].tolist()
    idx = {a: j for j, a in enumerate(ids)}
    events = {e["id"]: e for e in s["payments"]}
    links = defaultdict(list)
    for e in s["associations"]:
        links[e["account"]].append(e)
    cases = []
    strict = relay = 0
    for row in d["rows"]:
        core = row["core"]
        members = row["members"]
        scored = {a: {k: float(d["individual"][k][idx[a]]) for k in MODELS} for a in core}
        scores = {
            k: float(np.mean(sorted([v[k] for v in scored.values()])[-2:])) for k in MODELS
        }
        if len(core) > 1:
            for k in ["candidate", "logistic", "rank"]:
                scores["direct_" + k] = float(d["direct"][k][strict])
            strict += 1
            if row["family"] == "relay":
                scores["expert"] = d["expert"][relay]
                relay += 1
        tx = []
        for _, eid, a, b, amount in row["evidence"]:
            e = events[eid]
            require(
                (a, b, amount) == (e["sender"], e["receiver"], e["amount_paise"])
                and e["available_at"] <= s["cutoff"],
                "witness",
            )
            tx.append(e)
        require(tx, "Missing evidence")
        tx.sort(key=lambda e: (e["occurred_at"], e["id"]))
        associations = [
            e for a in sorted(members) for e in links[a] if e["available_at"] <= s["cutoff"]
        ]
        cases.append(
            dict(
                id=row["key"],
                family=row["family"],
                hub=row["hub"],
                core=core,
                context=row["context"],
                features=row["features"],
                scores=scores,
                accounts=scored,
                transactions=tx,
                links=associations,
                total=sum(e["amount_paise"] for e in tx),
            )
        )
    queues = {
        k: v
        for k, v in d["queues"].items()
        if k
        in [
            *MODELS,
            "hub_profile",
            "direct_candidate",
            "direct_rank",
            "direct_logistic",
            "expert",
        ]
    }
    for k, ix in queues.items():
        vals = [cases[j]["scores"][k.removeprefix("hub_")] for j in ix]
        require(np.all(np.isfinite(vals)) and vals == sorted(vals, reverse=True), k)
    return dict(
        schema="relay-review-1",
        version=version,
        world=i,
        cutoff=s["cutoff"],
        active=len(ids),
        payments=len(events),
        associations=len(s["associations"]),
        cases=cases,
        queues=queues,
    )


def score(i, b, version):
    require(i in WORLDS, "world")
    k = engine.key(i)
    t = perf_counter()
    s = read(checked(SOURCE, "observed/" + k))
    with gzip.open(checked(SOURCE, "history/" + k + ".gz")) as f:
        history = json.load(f)
    stages = {"read": perf_counter() - t}

    def timed(name, fn):
        def call(*args, **kwargs):
            t = perf_counter()
            result = fn(*args, **kwargs)
            stages[name] = stages.get(name, 0) + perf_counter() - t
            return result

        return call

    orig = {
        name: getattr(engine, name)
        for name in ["construct", "extract", "profile", "infer", "features", "apply"]
    }
    for name, fn in orig.items():
        setattr(engine, name, timed(name, fn))
    try:
        d = engine.predict(b, s, history)
    finally:
        for name, fn in orig.items():
            setattr(engine, name, fn)
    stages["inference"] = perf_counter() - t
    ref = D / f"{i}.json"
    require(digest(ref) == read(D / "validation.json")["files"][ref.name], "reference")
    old = read(ref)
    for field in ["individual", "direct"]:
        for name, p in d[field].items():
            np.testing.assert_allclose(p, old[field][name], rtol=0, atol=1e-6)
    require(d["queues"] == old["queues"], "order")
    stages["max_error"] = max(
        float(np.max(abs(p - old[f][name])))
        for f in ["individual", "direct"]
        for name, p in d[f].items()
    )
    stages["heads"] = len(d["individual"]) + len(d["direct"])
    result = package(i, s, d, version)
    stages["total"] = perf_counter() - t
    stages["peak_mib"] = psutil.Process().memory_info().peak_wset / 2**20
    return result, stages


def run(arg):
    t = perf_counter()
    version = verify()
    verification = perf_counter() - t
    t = perf_counter()
    b = engine.bundle_load()
    cold = perf_counter() - t
    stats = dict(verify=verification, load=cold, worlds={})
    for i in WORLDS if arg == "build" else [int(arg)]:
        result, stages = score(i, b, version)
        raw = encode(result)
        stats["worlds"][str(i)] = dict(**stages, digest=sha(raw), size=len(raw))
        if arg == "build":
            (BASE / f"{i}.json").write_bytes(raw)
            print(i, stages, flush=True)
        else:
            sys.stdout.buffer.write(raw)
    if arg == "build":
        (BASE / "performance.json").write_bytes(encode(stats))


if __name__ == "__main__":
    run(sys.argv[1])
