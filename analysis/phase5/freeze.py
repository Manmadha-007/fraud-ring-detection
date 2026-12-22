"""Seal observation-only runs, never open outcomes here."""

import json
import platform
import sys
from datetime import UTC, datetime
from time import perf_counter

import numpy as np
import psutil

from analysis.phase3.common import digest, save
from analysis.phase4.base import P
from analysis.phase5.inference import (
    CT,
    OUT,
    PRIOR,
    PRIVATE,
    REPO,
    ROOT,
    SOURCE,
    D,
    bundle_load,
    read,
    replay,
    require,
)


def lock(path, d):
    with path.open("x") as f:
        json.dump(d, f, sort_keys=True, default=lambda v: v.tolist(), allow_nan=False)


def stamp():
    return datetime.now(UTC).isoformat()


def inventory():
    paths = [
        SOURCE / "checksums.json",
        OUT / "protocol.md",
        REPO / "reports/phase3/accounts.json",
    ]
    for r in [PRIVATE, ROOT, CT, PRIOR, P]:
        path = r / "manifest.json"
        paths.append(path)
        m = read(path)
        for k, v in m["sha256" if r == PRIVATE else "files"].items():
            require(digest(r / k) == v, str(r / k))
    require(
        read(PRIVATE / "manifest.json")["source"]["hashes"][0] == digest(paths[0]), "source"
    )
    paths.extend(
        p
        for p in (REPO / "analysis").glob("*/*.py")
        if p.parent.name != "phase5" or p.stem in ("freeze", "inference", "evaluate")
    )
    return {p.relative_to(REPO).as_posix(): digest(p) for p in paths}


def check_dev(i, d):
    for task, field in [("account", "individual"), ("group", "direct")]:
        mask = np.load(P / f"{task}-val.npz")["w"] == i
        with np.load(P / f"pred-{task}.npz") as ref:
            for k in ref.files:
                np.testing.assert_allclose(d[field][k], ref[k][mask], atol=1e-6, err_msg=k)
        for k, path, name in (
            [("candidate", PRIOR / "group-validation", "context")]
            if task == "group"
            else [
                ("profile", CT / "scores", "profile_graph"),
                ("device_free", PRIOR / "stress", "no_device"),
                ("extended", PRIVATE / "extended_validation", "xgb_alt"),
                ("local", PRIVATE / "local_validation", "xgb_alt"),
            ]
        ):
            np.testing.assert_allclose(
                d[field][k], np.load(str(path) + ".npz")[name][mask], atol=1e-6, err_msg=k
            )


def run(dev):
    if not dev:
        require(not (D / "unsealed.json").exists(), "Already consumed")
        manifest = inventory()
        require(len(read(D / "validation.json")["times"]) == 12, "dev")
        if not (D / "freeze.json").exists():
            lock(
                D / "freeze.json",
                dict(
                    files=manifest,
                    time=stamp(),
                    python=platform.python_version(),
                    validation=digest(D / "validation.json"),
                ),
            )
        require(read(D / "freeze.json")["files"] == manifest, "changed")
    tic = perf_counter()
    b = bundle_load()
    cold = perf_counter() - tic
    times = []
    files = {}
    for i in range(37, 49) if dev else range(49, 67):
        tic = perf_counter()
        d = replay(b, i)
        times.append(perf_counter() - tic)
        path = D / f"{i}.json"
        if dev:
            check_dev(i, d)
            save(path, d)
        else:
            if not path.exists():
                lock(path, d)
            require(
                json.loads(json.dumps(d, default=lambda v: v.tolist(), allow_nan=False))
                == read(path),
                "Replay",
            )
        files[path.name] = digest(path)
        print(i, round(times[-1], 2), flush=True)
    result = dict(
        files=files,
        times=times,
        cold=cold,
        peak=psutil.Process().memory_info().peak_wset,
        end=stamp(),
    )
    if dev:
        save(D / "validation.json", result)
    else:
        result["freeze"] = digest(D / "freeze.json")
        if not (D / "sealed.json").exists():
            lock(D / "sealed.json", result)
        else:
            require(read(D / "sealed.json")["files"] == files, "seal")
            lock(D / "verified.json", dict(seal=digest(D / "sealed.json"), **result))


if __name__ == "__main__":
    run(sys.argv[1] == "dev")
