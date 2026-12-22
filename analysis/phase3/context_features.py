"""Visible 30-day ledger, with the decision day excluded from all historical profiles."""

import gzip
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from analysis.phase1.graphs import minute
from analysis.phase1.loader import checked
from analysis.phase3.common import (
    REPORT,
    ROOT,
    SOURCE,
    TRAIN,
    VAL,
    allowed,
    digest,
    graph,
    read,
    require,
    save,
)
from analysis.phase3.settlement_features import features
from analysis.phase3.settlement_graph import PRIVATE as PRIOR
from analysis.phase3.settlement_graph import verify

PRIVATE = ROOT.parent / "phase3-context"
OUT = REPORT / "context"
DAY = 1440
END = 30 * DAY


def ledger(snap, history):
    ids = {r["id"]: i for i, r in enumerate(snap["accounts"])}
    origin = minute(snap["cutoff"]) - END
    opened = [minute(a["opened_at"]) - origin for a in snap["accounts"]]
    overlap = {
        r["id"]: (
            minute(r["occurred_at"]) - origin,
            r["sender"],
            r["receiver"],
            r["amount_paise"],
            minute(r["available_at"]) - origin,
        )
        for r in snap["payments"]
    }
    require(len(overlap) == len(snap["payments"]), "Duplicate snapshot")
    keys = set()
    data = []
    for t, key, a, b, v, seen, ch, ccy in history:
        require(
            key not in keys and seen is not None and 0 < t <= seen <= END and v > 0 and a != b,
            "Invalid or duplicate history",
        )
        keys.add(key)
        u = ids[a]
        z = ids[b] if b else -1
        require(t >= opened[u] and (z < 0 or t >= opened[z]), "Before opening")
        if t > 22 * DAY:
            require(overlap.pop(key, None) == (t, a, b, v, seen), "History overlap")
        data.append((u, z, v, (END - t) // DAY, ch == "card", ch == "bank", ccy != "INR"))
    require(not overlap, "Missing snapshot rows")
    return np.asarray(data, dtype=np.int64).T, ids


def profile(events, ids, rows, days):
    n = len(ids)
    u, z, v, age, card, bank, fx = events
    past = (age > 0) & (age <= days)
    now = age == 0
    transfer = past & (z >= 0)

    def count(a, weight=None):
        return np.bincount(a, weights=weight, minlength=n)

    def safe(a, b):
        return a / np.maximum(1, b)

    daily = np.bincount((u[past] * days + age[past] - 1), minlength=n * days).reshape(n, days)
    incoming = count(z[transfer])
    outgoing = count(u[past])
    sent = count(u[past], v[past])
    received = count(z[transfer], v[transfer])
    active = (daily > 0).sum(1)
    prior = np.unique(u[transfer] * n + z[transfer], return_counts=True)
    pair, freq = prior
    src, dst = pair // n, pair % n
    clients = count(dst)
    suppliers = count(src)
    ex = count(u[past & (z < 0)])
    volume = count(u[transfer])
    flow = dict(
        hist_active=active / days,
        hist_daily_cv=safe(daily.std(1), daily.mean(1)),
        hist_peak=safe(daily.max(1), outgoing),
        hist_exit_rate=safe(ex, outgoing),
        hist_send_change=np.log1p(count(u[now], v[now])) - np.log1p(sent / days),
        hist_receipt_change=np.log1p(count(z[now & (z >= 0)], v[now & (z >= 0)]))
        - np.log1p(received / days),
        hist_activity_change=np.log1p(count(u[now])) - np.log1p(outgoing / days),
        hist_week_lag=safe(((daily[:, 7:] > 0) & (daily[:, :-7] > 0)).sum(1), active)
        if days > 7
        else np.zeros(n),
    )
    biz = dict(
        biz_clients=np.log1p(clients),
        biz_suppliers=np.log1p(suppliers),
        biz_returning=safe(count(dst[freq >= 2]), clients),
        biz_recurring_payees=safe(count(src[freq >= 2]), suppliers),
        biz_receipt_concentration=safe(count(dst, freq**2), incoming**2),
        biz_payout_concentration=safe(count(src, freq**2), volume**2),
        biz_inbound_share=safe(received, received + sent),
        biz_payout_breadth=safe(suppliers, clients + suppliers),
        biz_card_receipts=safe(count(z[transfer], card[transfer]), incoming),
        biz_bank_share=safe(count(u[past], bank[past]), outgoing),
        biz_fx_share=safe(count(u[past], fx[past]), outgoing),
        biz_supplier_reach=safe(count(src, np.log1p(clients[dst])), suppliers),
        biz_client_reach=safe(count(dst, np.log1p(suppliers[src])), clients),
    )
    # Only the witness pairs need per-day recurrence, amounts and relationship tenure.
    witnesses = [
        [(ids[a], ids[b], value) for _, _, a, b, value in r["evidence"] if b] for r in rows
    ]
    wanted = {a * n + b for legs in witnesses for a, b, _ in legs}
    cache = defaultdict(list)
    indices = np.flatnonzero(transfer & np.isin(u * n + z, list(wanted)))
    for j in indices:
        cache[u[j], z[j]].append((age[j], v[j]))
    records = []
    for r, legs in zip(rows, witnesses, strict=True):
        past_days = [{day for day, _ in cache[a, b]} for a, b, _ in legs]
        sizes = [len(d) for d in past_days]
        f = dict(
            hist_common=len(set.intersection(*past_days)),
            hist_seen=np.mean(np.array(sizes) > 0),
            hist_repeat=np.mean(sizes),
            hist_oldest=max(max(d, default=0) for d in past_days),
            hist_weekly=np.mean([bool(d & {7, 14, 21, 28}) for d in past_days]),
            hist_similar=np.mean(
                [
                    any(0.8 * amount <= val <= 1.2 * amount for _, val in cache[a, b])
                    for a, b, amount in legs
                ]
            ),
        )
        hub = ids[r["hub"]]
        for name, values in biz.items():
            f[name + "_hub"] = values[hub]
            f[name + "_mean"] = values[r["nodes"]].mean()
        records.append(dict(nodes=r["nodes"], features=f))
    require(records, "No candidate profile")
    names = list(records[0]["features"])
    group = np.asarray(
        [[r["features"][k] for k in names] for r in records if len(r["nodes"]) >= 2]
    )
    account = flow | biz
    projected = np.zeros((n, len(names)))
    for r in records:
        nodes = r["nodes"]
        projected[nodes] = np.maximum(projected[nodes], [r["features"][k] for k in names])
    acct = np.column_stack([*account.values(), projected[:, :6]])
    return acct, list(account) + names[:6], group, names


def build(g, snap, history, rows):
    events, ids = ledger(snap, history)
    require(rows, "No candidate profile")
    x, names, y, cols = features(g, list(ids), rows)
    out = dict(
        account=x[g["active"]],
        account_cols=names,
        group=y,
        group_cols=cols,
        ids=np.array(list(ids))[g["active"]],
        keys=[r["key"] for r in rows if len(r["nodes"]) >= 2],
    )
    for days in (7, 29):
        a, c, b, d = profile(events, ids, rows, days)
        require(np.isfinite(a).all() and np.isfinite(b).all(), "Profile")
        out[f"account{days}"] = a[g["active"]].astype("f")
        out[f"group{days}"] = b
        out["account_extra"] = c
        out["group_extra"] = d
    return out


def node_profiles(i):
    key = allowed(i)
    snap = read(checked(SOURCE, "observed/" + key))
    with gzip.open(checked(SOURCE, "history/" + key + ".gz"), "rb") as f:
        events, ids = ledger(snap, json.load(f))
    rows = read(ROOT / "observed" / f"{i}.json")["records"]
    a, c, _, _ = profile(events, ids, rows, 29)
    a = a[:, :21].astype("f")
    with np.load(PRIVATE / f"{i}.npz") as z:
        np.testing.assert_array_equal(z["account29"][:, :21], a[graph(i)["active"]])
    np.savez(PRIVATE / f"nodes-{i}.npz", x=a, names=c[:21])


def prepare(i):
    key = allowed(i)
    snap = read(checked(SOURCE, "observed/" + key))
    with gzip.open(checked(SOURCE, "history/" + key + ".gz"), "rb") as f:
        history = json.load(f)
    rows = read(ROOT / "observed" / f"{i}.json")["records"]
    data = build(graph(i), snap, history, rows)
    np.savez(PRIVATE / f"{i}.npz", **data)
    return [len(history), len(snap["payments"]), len(data["ids"]), len(data["keys"])]


def run():
    verify()
    for k, v in read(PRIOR / "manifest.json")["files"].items():
        require(digest(PRIOR / k) == v, "Settlement artifact drift")
    PRIVATE.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    counts = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for i, r in enumerate(pool.map(prepare, TRAIN + VAL), 1):
            counts.append(r)
            if i % 6 == 0:
                print(i, r, flush=True)
    save(
        OUT / "coverage.json",
        dict(train=np.sum(counts[:36], axis=0), validation=np.sum(counts[36:], axis=0)),
    )


if __name__ == "__main__":
    run()
