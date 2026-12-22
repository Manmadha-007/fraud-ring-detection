"""Population diagnostics and feasibility of strict transfer paths, without fitting."""

import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from common import DATA, dist, graph, save, verify

ROOT = DATA / "relay-v1"
DAY = timedelta(days=1)
MIN = timedelta(minutes=1)


def paths(events):
    """Two or three transfers before an exit. Enumerate from observations only."""
    incoming = defaultdict(list)
    for p in events:
        if p["kind"] == "transfer" and p["sender"] != p["receiver"]:
            incoming[p["receiver"]].append(p)
    options = {}
    for end in events:
        if end["kind"] != "exit":
            continue
        collector = end["sender"]
        choices = []
        for last in incoming[collector]:
            if last["time"] >= end["time"]:
                continue
            relay = last["sender"]
            for prev in incoming[relay]:
                if prev["time"] >= last["time"] or prev["sender"] == collector:
                    continue
                choices.append((relay, (prev["id"], last["id"])))
                for first in incoming[prev["sender"]]:
                    if first["time"] < prev["time"] and first["sender"] not in {
                        collector,
                        relay,
                    }:
                        choices.append((relay, (first["id"], prev["id"], last["id"])))
        if len({relay for relay, _ in choices}) >= 2:
            options[end["id"]] = choices
    return options


def inspect_world(meta):
    name = meta["id"]
    split = meta["split"]
    key = f"{split}/{name}.json"
    data = json.loads((ROOT / "observed" / key).read_bytes())
    cutoff = datetime.fromisoformat(data["cutoff"])
    ids = {a["id"]: i for i, a in enumerate(data["accounts"])}
    ps = data["payments"]
    links = data["associations"]
    for p in ps + links:
        p["time"] = datetime.fromisoformat(p["occurred_at"])
        p["delay"] = (
            datetime.fromisoformat(p["available_at"]) - p["time"]
        ).total_seconds() / 60
        if (
            p["delay"] < 0
            or p["time"] > cutoff
            or datetime.fromisoformat(p["available_at"]) > cutoff
        ):
            raise ValueError("Unavailable event")
    current = [p for p in ps if p["time"] > cutoff - DAY]
    dev = defaultdict(set)
    users = defaultdict(set)
    ben = defaultdict(set)
    benusers = defaultdict(set)
    devices_at = set()
    dests = set()
    for a in links:
        ref = (a["provider"], a["reference"])
        node = a["account"]
        if a["kind"] == "device":
            dev[node].add(ref)
            users[ref].add(node)
            devices_at.add((node, a["time"]))
        else:
            ben[node].add(ref)
            benusers[ref].add(node)
            dests.add((node, a["destination"], a["time"]))
    r = {
        "world": name,
        "split": split,
        "accounts": len(ids),
        "payments": len(ps),
        "links": len(links),
        "device_links": sum(a["kind"] == "device" for a in links),
        "device_accounts": len(dev),
        "beneficiary_accounts": len(ben),
        "shared_devices": sum(len(v) > 1 for v in users.values()),
        "shared_beneficiaries": sum(len(v) > 1 for v in benusers.values()),
        "quality": dist([a["quality"] for a in links if a["kind"] == "device"]),
        "available_later": sum(p["delay"] > 0 for p in ps),
        "duplicates": len(ps)
        - len({(p["sender"], p["receiver"], p["time"], p["amount_paise"]) for p in ps}),
        "daily_counts": [
            sum(cutoff - (d + 1) * DAY < p["time"] <= cutoff - d * DAY for p in ps)
            for d in range(8)
        ],
    }
    for window, events in (("history", ps), ("day", current)):
        tx = [p for p in events if p["kind"] == "transfer"]
        active = {a for p in events for a in (p["sender"], p["receiver"]) if a is not None}
        r[window] = {
            "graph": graph(
                len(ids), [ids[p["sender"]] for p in tx], [ids[p["receiver"]] for p in tx]
            ),
            "active": len(active),
            "transfers": len(tx),
            "exits": len(events) - len(tx),
            "inr": dist([p["amount_paise"] / 100 for p in events]),
            "same_sender_minute_extra": len(events)
            - len({(p["time"], p["sender"]) for p in events}),
        }
    r["zero_delay"] = sum(p["delay"] == 0 for p in ps)
    r["nonpositive"] = sum(p["amount_paise"] <= 0 for p in ps)
    r["missing_fields"] = sum(
        any(
            p.get(k) is None
            for k in ("id", "sender", "amount_paise", "occurred_at", "available_at")
        )
        for p in ps
    )
    r["device_references"] = len(users)
    r["beneficiary_references"] = len(benusers)
    r["link_horizon"] = sum(a["time"] > cutoff - DAY for a in links)
    # End test and validation analysis at unlabelled structural and quality checks.
    if split not in {"train", "teaching"}:
        return r, None
    choices = paths(current)
    inc = defaultdict(list)
    out = defaultdict(list)
    prior = set()
    for p in ps:
        if p["time"] <= cutoff - DAY:
            prior.add((p["sender"], p["receiver"]))
            continue
        out[p["sender"]].append(p)
        if p["receiver"]:
            inc[p["receiver"]].append(p)
    labels = json.loads((ROOT / "truth" / key).read_bytes())
    eps = labels["episodes"]
    cohorts = {k: set(v) for k, v in labels["benign_cohorts"].items()}
    core = {k for ep in eps for k in ep["core"]}
    collector = {ep["collector"] for ep in eps}
    cohorts.update(
        {
            "core": core,
            "collectors": collector,
            "relays": core - collector,
            "all_other": active - core,
            "other_excl_settlement": active - core - cohorts["settlement"],
        }
    )

    def features(a):
        delays = [
            (o["time"] - i["time"]).total_seconds() / 60
            for i in inc[a]
            for o in out[a]
            if o["time"] > i["time"] and o["receiver"]
        ]
        shared = any(len(users[x]) > 1 for x in dev[a])
        shared_b = any(len(benusers[x]) > 1 for x in ben[a])
        return {
            "count": 1,
            "in_and_out": int(bool(inc[a] and out[a])),
            "exit": int(any(o["kind"] == "exit" for o in out[a])),
            "shared_device": int(shared),
            "shared_beneficiary": int(shared_b),
            "nonwhole_out": int(any(o["amount_paise"] % 100 for o in out[a])),
            "beneficiary_at_payment": int(
                any((a, o["receiver"], o["time"]) in dests for o in out[a])
            ),
            "device_one_min_before_receipt": int(
                any((a, i["time"] - MIN) in devices_at for i in inc[a])
            ),
            "repeat_out": int(any((a, o["receiver"]) in prior for o in out[a])),
            "fast": int(any(d <= 15 for d in delays)),
            "delay_out": int(any(o["delay"] > 0 for o in out[a])),
            "activity": len(inc[a]) + len(out[a]),
        }

    table = {a: features(a) for a in active}
    signals = {}
    for group, nodes in cohorts.items():
        totals = Counter()
        for a in nodes & active:
            totals.update(table[a])
        signals[group] = dict(totals)
    # Membership tests below use submitted observations; truth is only for measuring coverage.
    byid = {p["id"]: p for p in current}
    covered = two_only = shared = 0
    sizes = []
    delays = []
    spans = []
    for ep in eps:
        sizes.append(len(ep["core"]))
        witnesses = set(ep["witnesses"])
        episode = [byid[k] for k in witnesses]
        exit_id = next(p["id"] for p in episode if p["kind"] == "exit")
        spans.append(
            (max(p["time"] for p in episode) - min(p["time"] for p in episode)).total_seconds()
            / 60
        )
        for relay in ep["relays"]:
            left = next(p["time"] for p in episode if p["receiver"] == relay)
            right = next(p["time"] for p in episode if p["sender"] == relay)
            delays.append((right - left).total_seconds() / 60)
        shared += int(any(table[a]["shared_device"] for a in ep["relays"]))
        for depth in (2, 3):
            paths_in = [
                (node, legs)
                for node, legs in choices.get(exit_id, [])
                if len(legs) <= depth
                and set(legs) <= witnesses
                and byid[legs[0]]["sender"] in ep["payers"]
            ]
            complete = {leg for _, legs in paths_in for leg in legs} | {
                exit_id
            } == witnesses and len({node for node, _ in paths_in}) >= 2
            if depth == 2:
                two_only += int(complete)
            else:
                covered += int(complete)
    relay_sets = [len({node for node, _ in choices[k]}) for k in choices]
    hubs = set().union(
        *(
            cohorts.get(k, set())
            for k in ("merchant", "subscription", "ecommerce", "payment_processor")
        )
    )
    hub_pairs = 0
    for exit_id, options in choices.items():
        if byid[exit_id]["sender"] in hubs:
            count = len({node for node, _ in options})
            hub_pairs += count * (count - 1) // 2
    witness_ids = {key for ep in eps for key in ep["witnesses"]}
    ring_events = [p for p in current if p["id"] in witness_ids]
    other_events = [p for p in current if p["id"] not in witness_ids]
    x = sum(len(ep["core"]) for ep in eps)
    direct = [p for p in current if p["receiver"] and p["sender"] in core]
    diagnostics = {
        "episodes": len(eps),
        "core": x,
        "inactive_core": len(core - active),
        "full_paths_2": two_only,
        "full_paths_3": covered,
        "shared_device_episodes": shared,
        "sizes": sizes,
        "relay_minutes": delays,
        "span_minutes": spans,
        "eligible_exits": len(choices),
        "eligible_benign_exits": sum(byid[k]["sender"] not in core for k in choices),
        "eligible_distinct_relays": relay_sets,
        "relay_pair_options": sum(v * (v - 1) // 2 for v in relay_sets),
        "hub_pairs": hub_pairs,
        "ring_events": len(ring_events),
        "ring_delayed": sum(p["delay"] > 0 for p in ring_events),
        "other_events": len(other_events),
        "other_delayed": sum(p["delay"] > 0 for p in other_events),
        "core_out": len(direct),
        "core_to_core": sum(p["receiver"] in core for p in direct),
        "signals": signals,
    }
    return r, diagnostics


def run():
    verify(ROOT)
    manifest = json.loads((ROOT / "manifest.json").read_bytes())["worlds"]
    rows = []
    checks = {}
    for meta in manifest:
        row, result = inspect_world(meta)
        rows.append(row)
        if result is not None:
            checks[meta["id"]] = result
    save("worlds.json", rows)
    summary = defaultdict(Counter)
    totals = Counter()
    metrics = defaultdict(list)
    for name, d in checks.items():
        if not name.startswith("world"):
            continue
        for key, value in d.items():
            if key == "signals":
                for group, c in value.items():
                    summary[group].update(c)
            elif isinstance(value, list):
                metrics[key].extend(value)
            else:
                totals[key] += value
    save(
        "training.json",
        {
            "totals": totals,
            "distributions": {k: dist(v) for k, v in metrics.items()},
            "signals": summary,
            "by_world": checks,
        },
    )
    print(dict(totals))


if __name__ == "__main__":
    run()
