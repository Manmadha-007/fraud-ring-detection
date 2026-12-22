"""Build per-world graph arrays exclusively from observed snapshots."""

import json
from datetime import datetime

import numpy as np

from scripts.pack import DATA, build, digest, dump

SOURCE = DATA / "relay-v3-refined"
OUT = DATA / "relay-v3-phase1"
SPLITS = {"train": 36, "validation": 12, "test": 12, "shift": 6}
WINDOWS = {"day": 1440, "week_plus_day": 11520}
LOCAL = [
    "received_count",
    "sent_count",
    "exit_count",
    "received_value",
    "sent_value",
    "exit_value",
    "idle_minutes",
    "retained_share",
    "fast_onward",
]
NETWORK = ["in_degree", "out_degree", "repeat_share", "reciprocal_degree"]
COLUMNS = [w + "_" + k for w in WINDOWS for k in LOCAL + NETWORK]


def minute(t):
    d = datetime.fromisoformat(t)
    if d.tzinfo is None or d.second or d.microsecond:
        raise ValueError("Expected offset-aware minute timestamps")
    return int(d.timestamp()) // 60


def features(n, src, dst, value, age):
    columns = []
    for window in WINDOWS.values():
        mask = age < window
        s, d, v, t = src[mask], dst[mask], value[mask], age[mask]
        transfer = d >= 0
        a, b = s[transfer], d[transfer]

        def count(i, weights=None, size=n):
            return np.bincount(i, weights, minlength=size)

        inc, out, ex = count(b), count(a), count(s[~transfer])
        received, sent, cash = (
            count(b, v[transfer]),
            count(a, v[transfer]),
            count(s[~transfer], v[~transfer]),
        )
        idle = np.full(n, window)
        np.minimum.at(idle, s, t)
        np.minimum.at(idle, b, t[transfer])
        flow = (received - sent - cash) / np.maximum(1, received + sent + cash)
        # Within each account's sorted receipt ages, find the closest strictly older receipt.
        stride = window + 1
        rcpt = np.sort(b * stride + t[transfer])
        paid = a * stride + t[transfer]
        j = np.searchsorted(rcpt, paid, side="right")
        prior = np.append(rcpt, (n + 1) * stride)[j]
        fast = count(a[(prior // stride == a) & (prior - paid <= 15)]) > 0
        pairs = np.unique(a * n + b)
        incoming, outgoing = count(pairs % n), count(pairs // n)
        repeat = (out - outgoing) / np.maximum(out, 1)
        mutual = count(pairs[np.isin(pairs, (pairs % n) * n + pairs // n)] // n)
        columns.extend(
            [
                *(np.log1p(x) for x in (inc, out, ex, received, sent, cash, idle)),
                flow,
                fast,
                np.log1p(incoming),
                np.log1p(outgoing),
                repeat,
                np.log1p(mutual),
            ]
        )
    return np.column_stack(columns).astype("float32")


def construct(snapshot):
    cut = minute(snapshot["cutoff"])
    accounts = [r["id"] for r in snapshot["accounts"]]
    idx = {a: i for i, a in enumerate(accounts)}
    n = len(idx)
    if n != len(accounts) or not n:
        raise ValueError("Account identity")
    opened = [minute(r["opened_at"]) for r in snapshot["accounts"]]
    if max(opened) > cut:
        raise ValueError("Future account")

    def visible(row):
        at = minute(row["occurred_at"])
        avail = minute(row["available_at"])
        if not cut - 11520 < at <= avail <= cut:
            raise ValueError("Outside observation window")
        return cut - at

    rows = snapshot["payments"]
    age = np.array([visible(p) for p in rows], dtype=np.int64)
    s = np.array([idx[p["sender"]] for p in rows], dtype=np.int64)
    d = np.array(
        [idx[p["receiver"]] if p["receiver"] is not None else -1 for p in rows], dtype=np.int64
    )
    v = np.array([p["amount_paise"] for p in rows], dtype=np.int64)
    keys = [p["id"] for p in rows]
    for p, a, b, lag in zip(rows, s, d, age, strict=True):
        if (
            p["status"] != "settled"
            or p["currency"] != "INR"
            or p["kind"] != ("exit" if b < 0 else "transfer")
            or a == b
            or opened[a] > cut - lag
            or (b >= 0 and opened[b] > cut - lag)
        ):
            raise ValueError("Invalid payment")
    if (v <= 0).any() or len(keys) != len(set(keys)):
        raise ValueError("Payment amount or identity")
    tr = d >= 0
    active = np.zeros(n, dtype=bool)
    active[s[age < 1440]] = True
    active[d[tr & (age < 1440)]] = True
    feat = features(n, s, d, v, age)
    if not np.isfinite(feat).all() or feat.shape != (n, len(COLUMNS)):
        raise ValueError("Feature matrix")
    graph = dict(
        x=feat,
        active=active,
        edge_index=np.vstack((s[tr], d[tr])),
        edge_paise=v[tr],
        edge_age=age[tr],
        exit_node=s[~tr],
        exit_age=age[~tr],
        exit_paise=v[~tr],
    )
    trace = dict(
        accounts=accounts,
        transfers=[k for k, ok in zip(keys, tr, strict=True) if ok],
        exits=[k for k, ok in zip(keys, tr, strict=True) if not ok],
    )
    links = snapshot["associations"]
    if len({r["id"] for r in links}) != len(links) or any(
        r["kind"] not in ("device", "beneficiary") for r in links
    ):
        raise ValueError("Association identity")
    for kind in ("device", "beneficiary"):
        refs = {}
        edges = []
        ids = []
        for r in links:
            if r["kind"] != kind:
                continue
            lag = visible(r)
            u = idx[r["account"]]
            if (
                minute(r["valid_until"]) <= cut
                or opened[u] > cut - lag
                or not 0 <= r["quality"] <= 1
            ):
                raise ValueError("Invalid association")
            ref = refs.setdefault((r["provider"], r["reference"]), len(refs))
            edges.append((u, ref, lag, r["quality"]))
            ids.append(r["id"])
        arr = np.asarray(edges).reshape(-1, 4)
        graph[kind + "_index"] = arr[:, :2].T.astype("int64")
        graph[kind + "_age"] = arr[:, 2].astype("int64")
        graph[kind + "_quality"] = arr[:, 3].astype("float32")
        trace[kind] = dict(ids=ids, references=list(refs))
    return graph, trace


def run():
    checks = json.loads((SOURCE / "checksums.json").read_bytes())
    seen = set()
    last = None
    worlds = []
    with build(OUT) as root:
        for split, count in SPLITS.items():
            folder = root / split
            folder.mkdir()
            paths = sorted((SOURCE / "observed" / split).glob("world-*.json"))
            if len(paths) != count:
                raise ValueError("Split changed")
            for p in paths:
                relative = p.relative_to(SOURCE).as_posix()
                if digest(p) != checks[relative] or p.stem != f"world-{len(worlds) + 1:03}":
                    raise ValueError("Unexpected input")
                snap = json.loads(p.read_bytes())
                g, trace = construct(snap)
                now = minute(snap["cutoff"])
                if (
                    len(g["x"]) != 6000
                    or seen.intersection(trace["accounts"])
                    or (last and now - last < 11520)
                ):
                    raise ValueError("World overlap or size")
                last = now
                seen.update(trace["accounts"])
                np.savez(folder / (p.stem + ".npz"), **g)
                dump(folder / (p.stem + ".json"), trace)
                worlds.append(dict(split=split, name=p.stem, source=checks[relative]))
            print(split, count, flush=True)
        dump(root / "schema.json", dict(columns=COLUMNS, worlds=worlds, version=1))


if __name__ == "__main__":
    run()
