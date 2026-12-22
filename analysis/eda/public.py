"""Scan every public event with bounded memory. Keep source units separate."""

import csv
import gzip
import hashlib
import itertools
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime

import numpy as np
from common import DATA, dist, graph, save, verify

ROOT = DATA / "public-v1"
OBS = ROOT / "observed"
TRUTH = ROOT / "truth"
MANIFEST = json.loads((ROOT / "manifest.json").read_bytes())["counts"]


def accounts(name):
    with (OBS / name / "accounts.csv").open("rb") as f:
        next(f)
        return {line.rstrip(): i for i, line in enumerate(f)}


def ibm(name):
    ids = accounts(name)
    n = len(ids)
    size = MANIFEST[name]["transactions"]
    y = np.zeros(size, dtype=bool)
    y[np.loadtxt(TRUTH / (name + ".csv"), skiprows=1, dtype=int) - 1] = True
    times = np.empty(size, "int32")
    src = np.empty(size, "int32")
    dst = np.empty_like(src)
    currencies = np.empty(size, "uint8")
    amount = np.empty(size, "float64")
    raw = np.empty(size, "V16")
    dates = {}
    codes = {}
    by_format = defaultdict(Counter)
    missing = bad_paid = bad_received = fx = fx_positive = same_bank = 0
    with gzip.open(OBS / name / "transfers.csv.gz", "rb") as f:
        next(f)
        for i, line in enumerate(f):
            index, record = line.rstrip().split(b",", 1)
            if int(index) != i + 1:
                raise ValueError("Missing event row")
            raw[i] = hashlib.blake2b(record, digest_size=16).digest()
            t, b, u, c, v, received, rc, paid, pc, fmt = record.split(b",")
            if b",," in record or not fmt or not t:
                missing += 1
            if t not in dates:
                dates[t] = int(
                    (
                        datetime.strptime(t.decode(), "%Y/%m/%d %H:%M") - datetime(2000, 1, 1)
                    ).total_seconds()
                    // 60
                )
            times[i] = dates[t]
            b, c = b.lstrip(b"0") or b"0", c.lstrip(b"0") or b"0"
            src[i] = ids[b + b"," + u]
            dst[i] = ids[c + b"," + v]
            same_bank += int(c == b)
            amount[i] = float(paid)
            bad_paid += int(amount[i] <= 0)
            bad_received += int(float(received) <= 0)
            currencies[i] = codes.setdefault(pc, len(codes))
            if rc != pc:
                fx += 1
                fx_positive += int(y[i])
            by_format[fmt][int(y[i])] += 1
    if i + 1 != size:
        raise ValueError("Truncated source")
    del ids
    positive_hashes = {v.tobytes() for v in raw[y]}
    raw.sort()
    dup = raw[1:] == raw[:-1]
    positive_repeats = int(sum(r.tobytes() in positive_hashes for r in raw[1:][dup]))
    duplicates = int(dup.sum())
    del raw, dup, positive_hashes
    day = (times - times.min() // 1440 * 1440) // 1440
    day_counts = np.bincount(day)
    day_y = np.bincount(day[y], minlength=len(day_counts))
    result = {
        "source": name,
        "rows": size,
        "positives": int(y.sum()),
        "missing_records": missing,
        "repeated_visible_rows": duplicates,
        "repeated_with_positive": positive_repeats,
        "first": min(dates).decode(),
        "last": max(dates).decode(),
        "out_of_order": int((np.diff(times) < 0).sum()),
        "minutes": len(dates),
        "daily_counts": day_counts.tolist(),
        "daily_positive": day_y.tolist(),
        "nonpositive_paid": bad_paid,
        "nonpositive_received": bad_received,
        "nonfinite_paid": int((~np.isfinite(amount)).sum()),
        "different_currency": fx,
        "fx_positive": fx_positive,
        "within_bank": same_bank,
        "positive_loops": int((src[y] == dst[y]).sum()),
        "formats": {k.decode(): [v[0] + v[1], v[1]] for k, v in sorted(by_format.items())},
        "positive_participants": len(np.union1d(src[y], dst[y])),
        "currencies": {},
    }
    for code, idx in sorted(codes.items()):
        mask = currencies == idx
        result["currencies"][code.decode()] = {
            "paid": dist(amount[mask]),
            "positive_paid": dist(amount[mask & y]),
        }
    del amount, currencies, mask, day
    # Consecutive records with identical sender and minute cannot be ordered from time alone.
    for key, endpoint in (("sender", src), ("receiver", dst)):
        pair = times.astype(np.int64) * n + endpoint
        pair.sort()
        result[key + "_minute_extra"] = int((pair[1:] == pair[:-1]).sum())
        del pair
    result["graph"] = graph(n, src, dst)
    # Inspect labelled pattern coverage independently of the transaction target.
    block_sizes = defaultdict(list)
    with (DATA / "ibm-aml-v8" / (name + "_Patterns.txt")).open(encoding="utf8") as f:
        for line in f:
            if line.startswith("BEGIN "):
                kind = line.split(" - ")[1].split(":")[0].strip()
                count = 0
            elif line.startswith("END "):
                block_sizes[kind].append(count)
            elif line.strip():
                count += 1
    result["patterns"] = {k: dist(v) for k, v in block_sizes.items()}
    save(name + ".json", result)
    print(name, size, result["graph"]["unique_pairs"], "done", flush=True)


def sim():
    graphs = {}
    nodes = {}
    positive = {}
    observations = {}
    for name in MANIFEST:
        if not name.startswith("20K"):
            continue
        with (OBS / name / "accounts.csv").open(encoding="utf-8") as f:
            balance = {row["nodeid"]: row["init_balance"] for row in csv.DictReader(f)}
        ids = {k: i for i, k in enumerate(balance)}
        nodes[name] = balance
        n = len(ids)
        y = np.zeros(n, dtype=bool)
        step = np.zeros(n, dtype=int)
        with (TRUTH / (name + ".csv")).open(encoding="utf-8") as f:
            for k, label, start in list(csv.reader(f))[1:]:
                y[ids[k]] = int(label)
                step[ids[k]] = int(start)
        positive[name] = {k for k, i in ids.items() if y[i]}
        with (OBS / name / "transfers.csv").open(encoding="utf-8") as f:
            rows = list(csv.reader(f))[1:]
        obs = {(u, v, value, t) for _, u, v, value, t in rows}
        observations[name] = obs
        src = np.array([ids[r[1]] for r in rows])
        dst = np.array([ids[r[2]] for r in rows])
        amount = np.array([float(r[3]) for r in rows])
        t = np.array([int(r[4]) for r in rows])
        degrees = np.bincount(src, minlength=n) + np.bincount(dst, minlength=n)
        diff = src != dst
        both = int((y[src] & y[dst] & diff).sum())
        graphs[name] = {
            "graph": graph(n, src, dst),
            "positive": y.sum(),
            "missing_fields": sum(r.count("") for r in rows),
            "repeated_visible_rows": len(rows) - len(obs),
            "nonpositive": int((amount <= 0).sum()),
            "amount": dist(amount),
            "steps": dist(t),
            "positive_step": dist(step[y]),
            "label_step_mismatch": int((y != (step >= 0)).sum()),
            "out_of_order": int((np.diff(t) < 0).sum()),
            "activity_positive": dist(degrees[y]),
            "activity_other": dist(degrees[~y]),
            "isolated_positive": int((y & (degrees == 0)).sum()),
            "both_positive_nonloop": both,
            "share_direct_positive_out": both / max(1, int((y[src] & diff).sum())),
            "step_counts": np.bincount(t).tolist(),
            "positive_balance": dist([float(balance[k]) for k in ids if y[ids[k]]]),
            "other_balance": dist([float(balance[k]) for k in ids if not y[ids[k]]]),
        }
    overlaps = {}
    for a, b in itertools.combinations(graphs, 2):
        shared = set(nodes[a]) & set(nodes[b])
        overlaps[a + " vs " + b] = {
            "shared_node_ids": len(shared),
            "same_balance": sum(nodes[a][k] == nodes[b][k] for k in shared),
            "shared_positive_ids": len(positive[a] & positive[b]),
            "shared_unique_records": len(observations[a] & observations[b]),
        }
    save("amlsim.json", {"graphs": graphs, "overlap": overlaps})


if __name__ == "__main__":
    verify(ROOT)
    if "sim" in sys.argv or len(sys.argv) == 1:
        sim()
    for name in ("HI-Small", "LI-Small"):
        if name in sys.argv or len(sys.argv) == 1:
            ibm(name)
    if len(sys.argv) == 1:
        a = accounts("HI-Small")
        b = accounts("LI-Small")
        save("ibm-overlap.json", {"common_keys": sum(key in b for key in a)})
