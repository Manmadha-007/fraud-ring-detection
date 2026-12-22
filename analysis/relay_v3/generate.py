"""Local synthetic Relay-v3. Integer time in minutes after the start of the 30 days."""

import argparse
import gzip
import itertools
import json
import random
import secrets
import time
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

from analysis.relay_v2.benchmark import baseline
from analysis.relay_v2.generate import HUBS, TYPES, require, rounded
from ring_review.scenarios.records import Account, Association, Payment, Snapshot
from scripts.pack import DATA, build, checksums, dump

D = 1440
END = 30 * D
LEFT = 22 * D
FAMILIES = ("relay", "cycle", "distribution")
BANDS = {"rare": 0.0005, "middle": 0.003, "dense": 0.006}
PROFILES = {
    "pilot": (3000, (3, 0, 0, 0), 0),
    "standard": (6000, (36, 12, 12, 6), 10),
    "small": (600, (3, 0, 0, 0), 90),
    "large": (12000, (36, 12, 12, 6), 100),
    "refined": (6000, (36, 12, 12, 6), 210),
}
CHANNELS = ("instant", "bank", "card", "cash")
# Stylized INR paise per foreign minor unit, unrelated to current exchange rates.
RATES = {"INR": 1, "USD": 85, "EUR": 95}


def design(profile):
    size, counts, offset = PROFILES[profile]
    dest = DATA / ("relay-v3" if profile == "standard" else "relay-v3-" + profile)
    lock = DATA / (dest.name + "-design.json")
    if not lock.exists():
        require(not dest.exists(), "Restore missing design before replay")
        worlds = []
        for split, count in zip(("train", "validation", "test", "shift"), counts, strict=True):
            for j in range(count):
                i = len(worlds)
                cutoff = datetime(2020, 1, 1, 18, 30, tzinfo=UTC) + timedelta(
                    days=37 * (offset + i)
                )
                worlds.append(
                    dict(
                        id=f"world-{i + 1:03}",
                        split=split,
                        band=list(BANDS)[j % 3],
                        seed=secrets.randbits(96),
                        cutoff=cutoff.isoformat(),
                        **({"refined": True} if profile == "refined" else {}),
                    )
                )
        with lock.open("x", encoding="utf8") as f:
            json.dump(dict(n=size, profile=profile, worlds=worlds), f, indent=2)
    cfg = json.loads(lock.read_bytes())
    require(
        cfg["n"] == size and cfg["profile"] == profile and len(cfg["worlds"]) == sum(counts),
        "Design mismatch",
    )
    return dest, cfg


def simulate(n, m):
    r = random.Random(m["seed"])  # noqa: S311 - simulation
    obs = random.Random(r.getrandbits(128))  # noqa: S311 - simulation
    keys = random.Random(r.getrandbits(128))  # noqa: S311 - simulation

    def token():
        return keys.randbytes(12).hex()

    shift = m["split"] == "shift"
    refined = m.get("refined", False)
    origin = datetime.fromisoformat(m["cutoff"]) - timedelta(days=30)

    def dt(t):
        return origin + timedelta(minutes=t)

    nodes = [token() for _ in range(n)]
    devices = {a: token() for a in nodes}
    alt = {a: token() for a in nodes}
    refs = {a: token() for a in nodes}
    cohort = defaultdict(list)
    types = dict(
        zip(nodes, r.choices(list(TYPES)[:5], weights=[39, 18, 17, 10, 16], k=n), strict=True)
    )
    size = n // (85 if refined else 100)
    for i, k in enumerate((*HUBS, "payroll")):
        for a in nodes[i * size : (i + 1) * size]:
            types[a] = k
    for a, k in types.items():
        cohort[k].append(a)
    merchants = [a for k in HUBS for a in cohort[k]]
    popular = r.sample(merchants, n // 100)
    opened = {a: END - D * r.randint(1, 30 if r.random() < 0.06 else 1800) for a in nodes}
    opening = {
        a: round(TYPES[k][2] * 100 * r.lognormvariate(0, 0.65)) for a, k in types.items()
    }
    # Activity and direction are correlated within a customer's network.
    quiet = {a for a in nodes if r.random() < (0.65 if types[a] == "dormant" else 0.13)}
    families = {}
    for i in range(0, n, 25):
        members = r.sample(nodes[i : i + 25], 4)
        for a in members:
            families[a] = members
            devices[a] = devices[members[0]]
            cohort["household"].append(a)
    for a in r.sample(merchants, len(merchants) // 4):
        devices[a] = devices[r.choice(popular)]
    orders = []
    funding = []
    day_scale = r.uniform(0.91, 1.1)
    for a, k in types.items():
        rate, typical, _ = TYPES[k]
        commercial = k in (*HUBS, "payroll", "small_business")
        rate *= day_scale * r.lognormvariate(-0.18, 0.64)
        if commercial:
            rate *= 0.55
        dormant_until = r.randrange(15, 30) if r.random() < 0.28 else 31
        main = r.choice(popular if r.random() < (0.06 if refined else 0.27) else merchants)
        peer = r.choice(families.get(a, nodes))
        supplier = r.choice(cohort["payment_processor"])
        pay = r.choice(cohort["payroll"])
        bill = r.choice(cohort["subscription"])
        payday = r.choice([1, 5, 25, 28])
        due = r.randint(1, 28)
        loyalty = r.betavariate(24 if refined else 11, 1.2)
        local = r.random() < (0.32 if refined else 0.24)
        if refined:
            # Stable household bill pooling. Separate from the labelled settlements.
            partner = r.choice(nodes)
            pooling = not commercial and partner != a and r.random() < 0.38
            if types[a] == "payment_processor":
                supplier = None
        for day in range(max(0, opened[a] // D), 30):
            start = day * D
            calendar = dt(start + 330)
            if a in quiet and day < dormant_until:
                continue
            if calendar.day == payday and k == "salary":
                orders.append(
                    (start + r.randint(500, 900), pay, a, r.randint(15000, 65000) * 100)
                )
            if calendar.day == due and k != "dormant":
                orders.append(
                    (start + r.randint(400, 1200), a, bill, r.choice([9900, 19900, 59900]))
                )
            if r.random() < (0.16 if commercial else 0.048):
                funding.append(
                    (
                        start + r.randrange(1, D),
                        a,
                        rounded(r, 100 * r.lognormvariate(9.8 if commercial else 8.3, 0.73)),
                    )
                )
            if r.random() < (0.005 if refined else 0.012):
                main = r.choice(merchants)
            weekend = calendar.weekday() > 4
            burst = r.random() < 0.055
            intensity = (
                rate * (0.72 if commercial else 1.12 if weekend else 1) * (2.4 if burst else 1)
            )
            peak = r.choice([565, 790, 1130, 1230])
            tick = r.expovariate(intensity)
            while tick < 1:
                tick += r.expovariate(intensity)
                minute = (
                    int(
                        r.gauss(
                            peak if burst else r.choice([565, 790, 1130, 1230]),
                            20 if burst else 145,
                        )
                    )
                    % 1439
                    + 1
                )
                if r.random() < (0.28 if commercial else 0.025):
                    b = None
                elif commercial:
                    b = supplier if r.random() < loyalty else r.choice(merchants)
                elif local and r.random() < 0.59:
                    b = peer if r.random() < loyalty else r.choice(nodes)
                else:
                    b = main if r.random() < loyalty else r.choice(merchants)
                value = rounded(r, min(9900000, typical * 100 * r.lognormvariate(0, 1.28)))
                orders.append((start + minute, a, b, value))
                if refined and b:
                    if (
                        pooling
                        and minute < 1350
                        and r.random() < 0.24
                        and opened[partner] <= start
                    ):
                        # Split an ordinary order into receipt and onward payment.
                        # Both orders are subject to the same balance check.
                        lag = int(r.lognormvariate(2.45, 0.87)) + 1
                        if minute + lag < D and partner != b:
                            orders[-1] = (start + minute, a, partner, value)
                            orders.append(
                                (
                                    start + minute + lag,
                                    partner,
                                    b,
                                    rounded(r, value * r.uniform(0.51, 1.05)),
                                )
                            )
                    elif day < 28 and r.random() < 0.00055:
                        orders.append((start + minute + r.randint(30, 2 * D), b, a, value))
                elif b and day < 29 and r.random() < 0.009:
                    orders.append((start + minute + D, b, a, value))
    balance = opening.copy()
    floor = opening.copy()
    events = []

    def latency():
        if obs.random() < 0.43:
            return 0
        return 1 + int(
            obs.expovariate(1 / (20 if shift else 5)) * (60 if obs.random() < 0.035 else 1)
        )

    def transfer(t, a, b, value):
        require(
            a != b and value > 0 and opened[a] <= t and (not b or opened[b] <= t), "Posting"
        )
        # Keep competing payments distinct, including same-minute ties.

        require(value > 0, "Invalid amount")

        balance[a] -= value
        if b:
            balance[b] += value
        key = token()
        when = t + latency()
        if obs.random() < (0.085 if shift else 0.022):
            when = None
        channel = obs.choices(CHANNELS[:3], [0.66, 0.22, 0.12])[0] if b else "cash"
        currency = (
            obs.choice(["USD", "EUR"])
            if channel == "bank" and value >= 10000 and (obs.random() < 0.12)
            else "INR"
        )
        events.append((t, key, a, b, value, when, channel, currency))
        return key, value

    declined = 0
    pending = Counter()
    last = None
    for t, a, b, v in sorted(
        [*orders, *[(t, None, a, v) for t, a, v in funding]], key=lambda x: x[0]
    ):
        if last != t:
            pending.clear()
            last = t
        if not a:
            balance[b] += v
        elif a != b and opened[a] <= t and (not b or opened[b] <= t):
            if balance[a] - pending[a] < v:
                declined += 1
                continue
            transfer(t, a, b, v)
            if b:
                pending[b] += v
            floor[a] = min(floor[a], balance[a] - pending[a])
    del orders
    # Independent groups with matched benign structures. No excluded customer type.
    pool = nodes.copy()
    r.shuffle(pool)
    episodes = []
    controls = []
    count = max(1, round(n * BANDS[m["band"]] * r.uniform(0.95, 1.05)))
    groups = [True] * count + [False] * round(n * 0.008)
    r.shuffle(groups)
    for flag in groups:
        shape = r.choices(FAMILIES, [0.55, 0.22, 0.23] if not shift else [0.2, 0.4, 0.4])[0]
        width = r.randint(2, 4)
        chains = (
            [[pool.pop() for _ in range(r.choice([1, 1, 1, 1, 2, 3]))] for _ in range(width)]
            if shape == "relay"
            else [[pool.pop()] for _ in range(width)]
        )
        collector = pool.pop()
        relays = [a for chain in chains for a in chain]
        core = [*relays, collector]
        payers = []
        for _ in range(width if shape == "relay" else 1):
            idx = next(i for i, a in enumerate(pool) if floor[a] >= 50000)
            payers.append(pool.pop(idx))
        if r.random() < (0.36 if flag else 0.30):
            for a in r.sample(core, 2):
                devices[a] = devices[collector]
        if not flag:
            cohort["settlement"].extend(core)
        cohort["contextual_payers"].extend(payers)
        days = (
            r.sample(range(1, 25), r.randint(1, 5))
            if r.random() < (0.43 if flag else 0.64)
            else []
        )
        days = [d for d in days if max(opened[x] for x in core + payers) <= END - (d + 1) * D]
        if refined:
            # Vary cadence independently of the label. Avoid a single cutoff burst.
            eligible = [
                d
                for d in range(1, 30)
                if max(opened[x] for x in core + payers) <= END - (d + 1) * D
            ]
            days = r.sample(eligible, min(len(eligible), r.choice([0, 1, 3, 5, 9, 14])))
        for day in [*days, 0]:
            base = END - (day + 1) * D
            center = int(r.gauss(r.choice([560, 780, 1100, 1220]), 160)) % 1440
            t = base + max(1, min(center - 55, 1170))
            delays = []
            if refined:
                # Draw a schedule jointly, rejecting runs crossing local midnight.
                while True:
                    anchor = int(r.gauss(r.choice([565, 790, 1130, 1230]), 145)) % 1439 + 1
                    speed = r.uniform(2.15, 3.35)
                    gaps = (
                        [len(chain) + 1 for chain in chains]
                        if shape == "relay"
                        else [width + int(shape == "cycle")]
                    )
                    schedules = [
                        [1 + int(r.lognormvariate(speed, 0.86)) for _ in range(k)] for k in gaps
                    ]
                    last_gap = 1 + int(r.lognormvariate(speed, 0.86))
                    if (
                        anchor
                        + (32 if shape == "relay" else 0)
                        + max(map(sum, schedules))
                        + last_gap
                        < D
                    ):
                        delays = [
                            last_gap,
                            *reversed(list(itertools.chain.from_iterable(schedules))),
                        ]
                        t = base + anchor
                        break
            witnesses = []

            def leg(at, a, b, amount, ws=witnesses):
                key, v = transfer(at, a, b, amount)
                ws.append(key)
                return v

            def wait(positive=flag, schedule=delays):
                if refined:
                    return schedule.pop()
                return min(
                    35, max(1, round(r.lognormvariate(2.62 if positive else 2.91, 0.92)))
                )

            def part(v):
                return min(v, rounded(r, v * r.uniform(0.61, 0.99)))

            def reserve(a, repetitions=days):
                return min(
                    floor[a] // (len(repetitions) + 1), rounded(r, r.lognormvariate(11.3, 1))
                )

            if shape == "relay":
                received = 0
                latest = t
                for a, chain in zip(payers, chains, strict=True):
                    amount = reserve(a)
                    at = t + r.randint(0, 32)
                    for b in [*chain, collector]:
                        sent = leg(at, a, b, amount)
                        latest = max(latest, at)
                        at += wait()
                        amount = part(sent)
                        a = b
                    received += sent
                t = latest
            else:
                received = leg(t, payers[0], collector, reserve(payers[0]))
                if shape == "cycle":
                    a = collector
                    for b in [*relays, collector]:
                        t += wait()
                        received = leg(t, a, b, part(received))
                        a = b
                else:
                    budget = received // (width + 1)
                    for b in relays:
                        t += wait()
                        received -= leg(t, collector, b, part(budget))
            exit_id = None
            if r.random() < 0.75:
                leg(t + wait(), collector, None, part(received))
                exit_id = witnesses[-1]
            if day == 0:
                (episodes if flag else controls).append(
                    dict(
                        episode_id=token(),
                        family=shape,
                        payers=payers,
                        collector=collector,
                        relays=relays,
                        core=core,
                        witnesses=witnesses,
                        exit_id=exit_id,
                    )
                )
    events.sort(key=lambda x: (x[0], x[1]))
    visible = set()
    payments = []
    links = []
    channels = {}
    for t, key, a, b, v, when, ch, ccy in events:
        if t <= LEFT:
            continue
        if when is not None and when <= END:
            visible.add(key)
            payments.append(
                Payment(
                    id=key,
                    sender=a,
                    receiver=b,
                    amount_paise=v,
                    occurred_at=dt(t),
                    available_at=dt(when),
                    kind="transfer" if b else "exit",
                )
            )
            channels[key] = [ch, ccy, round(v / RATES[ccy])]
        for device in [True, False]:
            if (not device and not b) or obs.random() > (0.19 if device else 0.16):
                continue
            at = t - obs.randint(-15, 30)
            end = at + obs.randint(1, 18) * D
            avail = at + latency()
            if at <= LEFT or at < opened[a] or (b and at < opened[b]) or not avail <= END < end:
                continue
            ref = (devices[a] if obs.random() < 0.9 else alt[a]) if device else refs[b]
            links.append(
                Association(
                    id=token(),
                    account=a,
                    kind="device" if device else "beneficiary",
                    destination=None if device else b,
                    reference=ref,
                    occurred_at=dt(at),
                    available_at=dt(avail),
                    valid_until=dt(end),
                    quality=round(obs.uniform(0.35, 1), 3),
                )
            )
    s = Snapshot(
        cutoff=dt(END),
        accounts=tuple(Account(id=a, opened_at=dt(opened[a])) for a in nodes),
        payments=tuple(payments),
        associations=tuple(links),
    )
    times = {x[1]: x[0] for x in events if x[0] > END - D}
    for e in episodes + controls:
        ts = [times[w] for w in e["witnesses"]]
        e.update(
            start=dt(min(ts)).isoformat(),
            end=dt(max(ts)).isoformat(),
            visible=[w for w in e["witnesses"] if w in visible],
        )
    core_set = {a for e in episodes for a in e["core"]}
    truth = dict(
        snapshot_id=s.fingerprint(),
        episodes=episodes,
        controls=controls,
        types=types,
        opening=opening,
        closing=balance,
        funding=funding,
        declined=declined,
        benign_cohorts={
            k: sorted(set(cohort[k]) - core_set)
            for k in (*HUBS, "payroll", "settlement", "contextual_payers", "household")
        },
    )
    return s, truth, events, channels


def validate(s, t, events, channels):
    origin = s.cutoff - timedelta(days=30)
    opened = {x.id: int((x.opened_at - origin).total_seconds() / 60) for x in s.accounts}
    money = t["opening"].copy()
    require(
        s.fingerprint() == t["snapshot_id"]
        and money.keys() == opened.keys() == t["types"].keys()
        and min(money.values()) >= 0,
        "Bad opening or snapshot",
    )
    current = {}
    ids = set()
    visible = {p.id: p for p in s.payments}
    credited = sorted(t["funding"], reverse=True)
    for at, node, value in credited:
        require(opened[node] <= at <= END and value > 0, "Funding")
    last = 0
    debits = Counter()
    credits = Counter()

    def post():
        for a, v in debits.items():
            require(money[a] >= v, "Insufficient funds")
            money[a] -= v
        for b, v in credits.items():
            money[b] += v
        credits.clear()
        debits.clear()

    for at, key, a, b, v, when, ch, ccy in events:
        require(
            0 < at <= END
            and at >= last
            and v > 0
            and key not in ids
            and a != b
            and opened[a] <= at
            and (not b or opened[b] <= at)
            and (when is None or when >= at)
            and ch in CHANNELS
            and ccy in RATES,
            "Posting integrity",
        )
        if at != last:
            post()
            last = at
        while credited and credited[-1][0] <= at:
            _, node, value = credited.pop()
            money[node] += value
        ids.add(key)
        debits[a] += v
        if b:
            credits[b] += v
        if at > END - D:
            current[key] = (at, a, b)
        if at > LEFT and when is not None and when <= END:
            p = visible.pop(key)
            require(
                (a, b, v) == (p.sender, p.receiver, p.amount_paise)
                and p.occurred_at == origin + timedelta(minutes=at)
                and p.available_at == origin + timedelta(minutes=when)
                and channels[key] == [ch, ccy, round(v / RATES[ccy])],
                "Mismatch",
            )
    post()
    for _, node, value in credited:
        money[node] += value
    require(
        money == t["closing"] and not visible and len(channels) == len(s.payments), "Ledger"
    )
    assigned = set()
    for ep in t["episodes"] + t["controls"]:
        c = ep["collector"]
        people = ep["payers"] + ep["core"]
        require(
            ep["core"] == [*ep["relays"], c]
            and not assigned.intersection(people)
            and len(people) == len(set(people))
            and ep["family"] in FAMILIES,
            "Roles",
        )
        assigned.update(people)
        ws = ep["witnesses"]
        require(
            len(ws) == len(set(ws)) and [w for w in ws if w in channels] == ep["visible"],
            "Witness visibility",
        )
        rows = [current[w] for w in ws]
        times = [x[0] for x in rows]
        require(
            all(
                origin + timedelta(minutes=fn(times)) == datetime.fromisoformat(ep[k])
                for fn, k in [(min, "start"), (max, "end")]
            ),
            "Episode interval",
        )
        if ep["exit_id"]:
            at, a, b = rows.pop()
            require(
                ws[-1] == ep["exit_id"] and a == c and not b and at > max(x[0] for x in rows),
                "Invalid exit",
            )
        if ep["family"] == "relay":
            lookup = {a: (time, b) for time, a, b in rows}
            require(
                len(rows) == len(lookup)
                and set(lookup) == set(people) - {c}
                and len(ep["payers"]) >= 2,
                "Chain senders",
            )
            seen = set()
            for a in ep["payers"]:
                time, b = lookup[a]
                require(b != c, "Missing relay")
                while b != c:
                    require(
                        b in ep["relays"] and b not in seen and lookup[b][0] > time, "Chain"
                    )
                    seen.add(b)
                    time, b = lookup[b]
            require(seen == set(ep["relays"]), "Coverage")
        else:
            route = [*ep["payers"], c, *ep["relays"], c]
            expected = (
                list(itertools.pairwise(route))
                if ep["family"] == "cycle"
                else [(ep["payers"][0], c), *((c, b) for b in ep["relays"])]
            )
            require(
                [(a, b) for _, a, b in rows] == expected and times == sorted(set(times)),
                "Motif",
            )


def process(root, cfg, write):
    records = []
    seen = set()
    seeds = set()
    previous = None
    for m in cfg["worlds"]:
        key = Path(m["split"]) / (m["id"] + ".json")
        obs = root / "observed" / key
        truth = root / "truth" / key
        hist = root / "history" / key.with_suffix(".json.gz")
        side = root / "channels" / key
        if write:
            s, t, events, channels = simulate(cfg["n"], m)
            validate(s, t, events, channels)
            obs.parent.mkdir(exist_ok=True, parents=True)
            obs.write_bytes(s.model_dump_json().encode())
            dump(side, channels)
            published = [e for e in events if e[5] is not None and e[5] <= END]
            hist.parent.mkdir(exist_ok=True, parents=True)
            hist.write_bytes(
                gzip.compress(
                    json.dumps(published, separators=(",", ":")).encode(),
                    compresslevel=1,
                    mtime=0,
                )
            )
            t["withheld"] = [e for e in events if e[5] is None or e[5] > END]
            dump(truth, t)
        else:
            s = Snapshot.model_validate_json(obs.read_bytes())
            t = json.loads(truth.read_bytes())
            channels = json.loads(side.read_bytes())
            published = json.loads(gzip.decompress(hist.read_bytes()))
            require(
                all(e[5] is not None and e[5] <= END for e in published)
                and all(e[5] is None or e[5] > END for e in t["withheld"]),
                "Future leakage",
            )
            events = sorted(published + t["withheld"])
            validate(s, t, events, channels)
        keys = set(t["types"]) | {a.reference for a in s.associations}
        require(
            not keys.intersection(seen)
            and m["seed"] not in seeds
            and s.cutoff == datetime.fromisoformat(m["cutoff"])
            and (not previous or s.cutoff - previous > timedelta(days=30)),
            "World overlap",
        )
        previous = s.cutoff
        seen.update(keys)
        seeds.add(m["seed"])
        records.append(
            m
            | dict(
                accounts=len(s.accounts),
                payments=len(s.payments),
                history=len(published),
                associations=len(s.associations),
                episodes=len(t["episodes"]),
                core_accounts=sum(len(e["core"]) for e in t["episodes"]),
                snapshot_id=t["snapshot_id"],
            )
        )
        print("generated" if write else "verified", m["id"], len(published), flush=True)
        del events, s, t, channels, published
    return dict(generator="relay-v3", profile=cfg["profile"], synthetic=True, worlds=records)


def run(profile, mode):
    baseline()
    dest, cfg = design(profile)
    start = time.monotonic()
    if mode == "reserve":
        return
    if mode == "generate":
        with build(dest) as root:
            dump(root / "manifest.json", process(root, cfg, True))
    else:
        require(
            checksums(dest) == json.loads((dest / "checksums.json").read_bytes()), "Checksum"
        )
        require(
            process(dest, cfg, False) == json.loads((dest / "manifest.json").read_bytes()),
            "Totals",
        )
    rows = json.loads((dest / "manifest.json").read_bytes())["worlds"]
    print(
        {
            k: sum(w[k] for w in rows)
            for k in (
                "accounts",
                "payments",
                "history",
                "associations",
                "episodes",
                "core_accounts",
            )
        }
    )
    print(round(time.monotonic() - start, 1), "seconds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("mode", choices=["reserve", "generate", "verify"])
    args = parser.parse_args()
    run(args.profile, args.mode)
