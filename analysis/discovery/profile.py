"""Compare eight-day nonloop graph profiles and train-only shortcut checks."""

import gzip
import json

import numpy as np

from analysis.discovery.evaluate import ROOTS
from analysis.discovery.reference import OUT
from analysis.relay_v2.benchmark import baseline
from analysis.relay_v2.compare import summarize
from analysis.relay_v3.compare import read, save
from analysis.relay_v3.matched import audit
from scripts.pack import REPO


def graph(g):
    return dict(
        top=g["top1pct_incidence"],
        reciprocal=g["reciprocated_pairs"] / g["unique_pairs"],
        repeat=g["repeat_nonloop"] / (g["edges"] - g["loops"]),
        both=g["in_and_out"] / g["nodes"],
        scc=g["largest_strong"] / g["nodes"],
        isolates=g["isolates"] / g["nodes"],
        weak=g["largest_weak"] / g["nodes"],
    )


def profile(d, m):
    gs = [graph(w["graph"]) for w in d["worlds"]]
    c = d["totals"]
    days = (
        np.array([w["days"] for w in d["worlds"]]).sum(axis=0)
        if "days" in d["worlds"][0]
        else None
    )
    r = dict(
        graph={k: float(np.mean([g[k] for g in gs])) for k in gs[0]},
        old=c["full_reach3"],
        episodes=c["episodes"],
        tv=d["tv"]["detail"],
        spike=days[-1] / days[:-1].mean() - 1 if days is not None else None,
        hidden_device=1 - c["shared_episodes"] / c["episodes"],
        night_gap=c["witness_night"] / c["witness"] - c["background_night"] / c["background"],
        fraction_gap=c["witness_fraction"] / c["witness"]
        - c["background_fraction"] / c["background"],
    )
    for g in ("settlement", "other", "core"):
        group = d["cohorts"][g]
        r[g] = {
            k: group[k] / group["n"]
            for k in ["both", "fast", "frac", "missing_device", "missing_ben", "repeat"]
        }
    for g in ("other", "control"):
        r[g + "_match"] = {
            k: (m[g + "_positive_" + k] - m[g + "_negative_" + k]) / m[g + "_overlap"]
            for k in ["fast", "repeat", "fraction"]
        }
        r[g + "_match"]["support"] = m[g + "_overlap"] / m["core"]
    return r


def run():
    ibm = baseline()
    prev = REPO / "reports/eda-v3"
    d = read(prev / "summary.json")
    m = read(prev / "matched.json")
    results = {}
    for name, r in ibm.items():
        if d["ibm"][name]["graph"] != r["graph"]:
            raise ValueError("Reference changed")
        results[name] = {"graph": graph(r["graph"])}
    for k in ("v2", "v3"):
        results[k] = profile(d[k], m[k])
    root = ROOTS["refined"]
    refined, _ = summarize("v3-refined")
    for w, f in zip(
        refined["worlds"], sorted((root / "history/train").glob("world-*.json.gz")), strict=True
    ):
        times = json.loads(gzip.decompress(f.read_bytes()))
        w["days"] = np.bincount([(row[0] - 1) // 1440 for row in times], minlength=30)
        del times
    results["refined"] = profile(refined, audit(root))
    save(OUT / "profiles.json", results)


if __name__ == "__main__":
    run()
