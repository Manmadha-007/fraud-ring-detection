"""Training-only direct standardization on exact incoming and outgoing counts."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta

from analysis.relay_v3.compare import OUT, read, save
from scripts.pack import DATA


def audit(root):
    totals = Counter()
    for path in sorted((root / "observed/train").glob("*.json")):
        s = read(path)
        left = datetime.fromisoformat(s["cutoff"]) - timedelta(days=1)
        sent = defaultdict(list)
        inc = defaultdict(list)
        prior = set()
        for p in s["payments"]:
            a, b = p["sender"], p["receiver"]
            at = datetime.fromisoformat(p["occurred_at"])
            if at <= left:
                prior.add((a, b))
            else:
                sent[a].append((at, b, p["amount_paise"]))
                if b:
                    inc[b].append(at)
        signals = {}
        for a in set(sent) | set(inc):
            outgoing = sent[a]
            signals[a] = (
                (len(inc[a]), len(outgoing)),
                dict(
                    fast=any(
                        b and 0 < (y - x).total_seconds() <= 900
                        for y, b, _ in outgoing
                        for x in inc[a]
                    ),
                    repeat=any((a, b) in prior for _, b, _ in outgoing),
                    fraction=any(v % 100 for _, _, v in outgoing),
                ),
            )
        t = read(root / "truth/train" / path.name)
        core = {a for e in t["episodes"] for a in e["core"]}
        controls = set(t["benign_cohorts"]["settlement"])
        strata = defaultdict(lambda: defaultdict(Counter))
        for a, (key, row) in signals.items():
            g = "core" if a in core else "control" if a in controls else "other"
            strata[key][g].update(row | {"n": 1})
            totals[g] += 1
            for k, value in row.items():
                totals[g + "_" + k] += value
        for groups in strata.values():
            for g in ("other", "control"):
                a, b = groups["core"], groups[g]
                overlap = min(a["n"], b["n"])
                if overlap:
                    totals[g + "_overlap"] += overlap
                    for label, part in [("positive", a), ("negative", b)]:
                        for k in ["fast", "fraction", "repeat"]:
                            totals[g + "_" + label + "_" + k] += part[k] * overlap / part["n"]
    return totals


if __name__ == "__main__":
    results = {
        k: audit(DATA / folder)
        for k, folder in [("v2", "relay-v2-revision"), ("v3", "relay-v3")]
    }
    print(results)
    save(OUT / "matched.json", results)
