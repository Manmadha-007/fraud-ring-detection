"""Use two fixed IBM windows before inspecting an INR revision."""

import gzip
import json
import sys
from array import array

import numpy as np

from scripts.pack import REPO

sys.path.insert(0, str(REPO / "analysis/eda"))
from common import graph, verify

REPORT = REPO / "reports/eda-v2"


def run():
    from public import OBS, ROOT, accounts

    verify(ROOT)
    results = {}
    for name in ("HI-Small", "LI-Small"):
        index = accounts(name)
        src, dst = array("i"), array("i")
        days = np.zeros(8, dtype=int)
        with gzip.open(OBS / name / "transfers.csv.gz", "rb") as f:
            next(f)
            for line in f:
                _, date, b, u, c, v, _ = line.split(b",", 6)
                if b"2022/09/01" <= date[:10] <= b"2022/09/08":
                    days[int(date[8:10]) - 1] += 1
                    src.append(index[(b.lstrip(b"0") or b"0") + b"," + u])
                    dst.append(index[(c.lstrip(b"0") or b"0") + b"," + v])
        n = len(index)
        del index
        baseline = json.loads((REPO / "reports/eda" / (name + ".json")).read_bytes())
        if days.tolist() != baseline["daily_counts"][:8]:
            raise ValueError("IBM inventory mismatch")
        g = graph(n, src, dst)
        results[name] = dict(
            graph=g,
            counts=days.tolist(),
            all_rows=baseline["rows"],
            positives=baseline["positives"],
        )
        print(
            name,
            len(src),
            g["degree"]["median"],
            g["repeat_nonloop"] / (len(src) - g["loops"]),
            g["top1pct_incidence"],
            flush=True,
        )
    REPORT.mkdir(exist_ok=True)
    (REPORT / "ibm.json").write_text(
        json.dumps(results, indent=2, default=lambda v: v.item()) + "\n", encoding="utf8"
    )


def baseline():
    path = REPORT / "ibm.json"
    if not path.exists():
        run()
    data = json.loads(path.read_bytes())
    if set(data) != {"HI-Small", "LI-Small"}:
        raise ValueError("Missing IBM reference")
    for name, row in data.items():
        g = row["graph"]
        print(
            name,
            "8-day repeat share",
            round(g["repeat_nonloop"] / (g["edges"] - g["loops"]), 4),
        )
    return data


if __name__ == "__main__":
    run()
