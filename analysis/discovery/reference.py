"""Recheck IBM inventory first and exercise the transfer-only detector on day eight."""

import gzip
from collections import Counter
from decimal import Decimal

from analysis.discovery.search import Edge, consolidate, discover, maximal
from analysis.relay_v2 import benchmark
from analysis.relay_v3.compare import save
from scripts.pack import DATA, REPO

OUT = REPO / "reports/discovery"


def run():
    original = benchmark.baseline()
    benchmark.REPORT = REPO / ".cache" / "discovery"
    benchmark.run()
    if original != benchmark.baseline():
        raise ValueError("IBM reference drift")
    results = {}
    for name, r in original.items():
        edges = []
        n = 0
        with gzip.open(
            DATA / "public-v1" / "observed" / name / "transfers.csv.gz", "rt", encoding="utf8"
        ) as f:
            next(f)
            for row in f:
                key, stamp, b, u, c, v, _, recv, value, pay, _ = row.rstrip().split(",")
                if stamp[:10] != "2022/09/08":
                    continue
                n += 1
                if recv != pay or pay != "Rupee":
                    continue
                a, z = f"{int(b)}/{u}", f"{int(c)}/{v}"
                amt = int(Decimal(value) * 100)
                if a != z and amt > 0:
                    edges.append(
                        Edge(3600 * int(stamp[11:13]) + 60 * int(stamp[14:16]), key, a, z, amt)
                    )
        if n != r["counts"][-1]:
            raise ValueError("Day mismatch")
        proposals, caps = discover(edges)
        results[name] = dict(
            all_rows=n,
            transfers=len(edges),
            proposals=Counter(p.family for p in maximal(consolidate(proposals))),
            omitted=caps,
        )
        print(name, results[name], flush=True)
    save(OUT / "reference.json", results)


if __name__ == "__main__":
    run()
