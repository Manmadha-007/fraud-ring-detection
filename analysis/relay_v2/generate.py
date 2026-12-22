"""Offline simulation. Roles and accounting never enter the observed snapshot."""

import argparse
import functools
import json
import math
import operator
import random
import secrets
import time
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psutil

from ring_review.scenarios.records import Account, Association, Payment, Snapshot, project
from scripts.pack import DATA, build, checksums, dump

DAY = timedelta(days=1)
MIN = timedelta(minutes=1)
ORIGIN = datetime(2027, 1, 1, 18, 30, tzinfo=UTC)  # midnight India
PROFILES = {
    # accounts per world, split counts, population offset (disjoint dates)
    "small": (500, (2, 1, 1, 1), 0),
    "pilot": (1800, (2, 0, 0, 0), 10),
    "standard": (1800, (42, 12, 12, 6), 20),
    "large": (2600, (72, 18, 18, 12), 100),
    "revision-pilot": (2000, (3, 0, 0, 0), 225),
    "revision": (2000, (48, 15, 15, 6), 230),
}
SPLITS = ("train", "validation", "test", "shift")
HUBS = ("merchant", "ecommerce", "subscription", "payment_processor")
# Relative daily activity, INR median ticket and initial funding in INR
TYPES = {
    "salary": (1.65, 200, 36000),
    "student": (1.05, 120, 18000),
    "freelance": (1.4, 350, 46000),
    "small_business": (2.6, 850, 145000),
    "dormant": (0.025, 280, 16000),
    "merchant": (2.3, 750, 140000),
    "ecommerce": (2.4, 950, 250000),
    "subscription": (1.45, 600, 120000),
    "payment_processor": (4, 1450, 350000),
    "payroll": (1.3, 700, 8500000),
}


def plan(profile):
    n, counts, offset = PROFILES[profile]
    dest = DATA / ("relay-v2" if profile == "standard" else "relay-v2-" + profile)
    lock = DATA / (dest.name + "-design.json")
    if not lock.exists():
        rows = []
        for split, count in zip(SPLITS, counts, strict=True):
            for _ in range(count):
                i = len(rows)
                rows.append(
                    dict(
                        id=f"world-{i + 1:03d}",
                        split=split,
                        seed=secrets.randbits(96),
                        **({"revision": 1} if profile.startswith("revision") else {}),
                        cutoff=(ORIGIN + (offset + i) * 38 * DAY).isoformat(),
                    )
                )
        with lock.open("x", encoding="utf8") as f:
            json.dump(dict(profile=profile, n=n, worlds=rows), f, indent=2)
    design = json.loads(lock.read_bytes())
    if (
        design["profile"] != profile
        or design["n"] != n
        or Counter(w["split"] for w in design["worlds"])
        != Counter(dict(zip(SPLITS, counts, strict=True)))
    ):
        raise ValueError("Design differs from fixed profile")
    return dest, design


def rounded(r, paise):
    step = r.choices([1, 100, 1000], weights=[0.38, 0.42, 0.20])[0]
    return max(100, round(paise / step) * step)


def population(n, meta):
    r = random.Random(meta["seed"])  # noqa: S311 - reproducible simulation
    # Separate streams for opaque keys, observation and economic activity
    keys = random.Random(r.getrandbits(128))  # noqa: S311 - reproducible simulation
    obs = random.Random(r.getrandbits(128))  # noqa: S311 - reproducible simulation

    def token():
        return keys.randbytes(12).hex()

    cut = datetime.fromisoformat(meta["cutoff"])
    start = cut - 8 * DAY
    shift = meta["split"] == "shift"
    revised = bool(meta.get("revision"))
    ids = [token() for _ in range(n)]
    types = dict(
        zip(ids, r.choices(list(TYPES)[:5], weights=[45, 19, 18, 10, 8], k=n), strict=True)
    )
    for i, k in enumerate((*HUBS, "payroll")):
        for a in ids[i * (n // 100) : (i + 1) * (n // 100)]:
            types[a] = k
    cohorts = defaultdict(list)
    for a, k in types.items():
        cohorts[k].append(a)
    opened = {
        a: cut - r.randint(1 if types[a] not in (*HUBS, "payroll") else 60, 1800) * DAY
        for a in ids
    }
    for a in r.sample(ids[n // 10 :], n // 24):
        opened[a] = cut - r.randint(1, 16) * DAY
    accounts = [Account(id=a, opened_at=opened[a]) for a in ids]
    devices = {a: token() for a in ids}
    refs = {a: token() for a in ids}
    merchants = functools.reduce(operator.iadd, (cohorts[k] for k in HUBS), [])
    popular = r.sample(merchants, n // 100) if revised else []
    # Local contacts, shared households and persistent commercial preferences
    contacts = {}
    for i in range(0, n, 25):
        block = ids[i : i + 25]
        for a in block:
            contacts[a] = r.sample(block, 5) + r.sample(ids, 3)
        family = r.sample(block, 3)
        cohorts["household"].extend(family)
        for a in family:
            contacts[a].extend(family * 3)
            devices[a] = devices[family[0]]
    for a in r.sample(merchants, len(merchants) // 4):
        devices[a] = devices[merchants[0 if r.random() < 0.2 else r.randrange(len(merchants))]]
    balance = {}
    orders = []
    activity = r.uniform(0.88, 1.16)
    for a, k in types.items():
        rate, ticket, funds = TYPES[k]
        balance[a] = round(100 * funds * r.lognormvariate(0, 0.48))
        rate *= activity * r.lognormvariate(-0.18, 0.6)
        ticket *= r.lognormvariate(0, 0.43)
        fav = r.sample(merchants, 4)
        if revised:
            # Customers differ in how often they return to their main counterparties.
            if r.random() < 0.36:
                fav[0] = r.choice(popular)
            peers = [x for x in contacts[a] if x != a]
            partner = r.choice(peers or ids)
            loyalty = r.betavariate(6, 1.25)
            if r.random() < 0.22:
                rate *= 0.09
        drift = r.uniform(-0.38, 0.38)
        return_day = r.randrange(36) if k == "dormant" and r.random() < 0.46 else 36
        payroll = r.choice(cohorts["payroll"])
        payday = r.choice([1, 5, 25, 28])
        bill_day = r.randrange(1, 29)
        bill = r.choice(cohorts["subscription"])
        for day in range(max(0, 35 - (cut - opened[a]).days), 35):
            base = cut - (35 - day) * DAY
            local = base + 330 * MIN
            if k == "salary" and local.day == payday:
                orders.append(
                    (
                        base + r.randint(480, 960) * MIN,
                        payroll,
                        a,
                        rounded(r, 100 * r.uniform(15000, 65000)),
                    )
                )
            if local.day == bill_day and a != bill and k != "dormant":
                orders.append(
                    (
                        base + r.randint(360, 1200) * MIN,
                        a,
                        bill,
                        rounded(r, r.choice([9900, 29900, 59900])),
                    )
                )
            if r.random() < 0.065:
                fav[r.randrange(1 if revised else 0, 4)] = r.choice(merchants)
            commercial = k in (*HUBS, "small_business", "payroll")
            scale = (0.68 if commercial else 1.14) if local.weekday() > 4 else 1
            intensity = (rate if day < return_day else 1.15) * scale * (1 + drift * day / 35)
            # Poisson arrivals within days, with occasional shopping bursts
            burst = r.random() < 0.075
            intensity *= 2.6 if burst else 1
            peak = r.choice([570, 790, 1130, 1260])
            t = r.expovariate(intensity)
            while t < 1:
                t += r.expovariate(intensity)
                center = peak if burst else r.choice([560, 780, 1140, 1250])
                if commercial:
                    center = 850
                minute = round(r.gauss(center, 16 if burst else 160)) % 1440
                at = base + max(1, minute) * MIN
                if r.random() < (0.09 if commercial else 0.022):
                    b = None
                elif r.random() < 0.635 and not commercial:
                    if revised and r.random() < loyalty:
                        b = fav[0]
                    else:
                        b = r.choice(fav if r.random() < 0.68 else merchants)
                elif revised and r.random() < loyalty:
                    b = partner
                else:
                    b = r.choice(contacts[a] if r.random() < 0.64 else ids)
                if b == a or (b and opened[b] > at):
                    continue
                size = ticket * (1 if b in fav else 1.65)
                amount = rounded(r, 100 * min(99000, r.lognormvariate(math.log(size), 1.06)))
                orders.append((at, a, b, amount))
    # Settle ordinary instructions. Opening funding becomes available at account opening.
    payments = []

    def emit(at, a, b, amount):
        event = Payment(
            id=token(),
            sender=a,
            receiver=b,
            amount_paise=amount,
            kind="transfer" if b else "exit",
            occurred_at=at,
            available_at=at + latency() * MIN,
        )
        payments.append(event)
        return event.id

    def latency():
        if obs.random() < 0.43:
            return 0
        return 1 + int(
            obs.expovariate(1 / (18 if shift else 5)) * (60 if obs.random() < 0.035 else 1)
        )

    opening = None
    declined = 0
    floor = {}
    # Keep distinct instructions. Schedule a collision at the nearest free minute
    # within its local day before applying the balance check.
    scheduled = {}
    for at, a, b, amount in orders:
        if (at, a, b, amount) in scheduled:
            base = cut - ((cut - at).days + 1) * DAY
            at = min(
                (
                    base + i * MIN
                    for i in range(1, 1440)
                    if (base + i * MIN, a, b, amount) not in scheduled
                ),
                key=lambda candidate, original=at: abs(candidate - original),
            )
        scheduled[at, a, b, amount] = None
    # Stable original order for distinct instructions at tied timestamps.
    for at, a, b, amount in sorted(scheduled, key=lambda row: row[0]):
        if opening is None and at > start:
            opening = balance.copy()
            floor = balance.copy()
        if amount > balance[a]:
            declined += 1
            continue
        balance[a] -= amount
        if b:
            balance[b] += amount
        if at > start:
            emit(at, a, b, amount)
            floor[a] = min(floor[a], balance[a])
    if opening is None:
        raise ValueError("No snapshot activity")
    del orders
    # Reserve from each payer's minimum free funds. Every downstream leg spends
    # only a fraction of a strictly earlier receipt. No synthetic credit injections.
    pool = [a for a in ids if opened[a] <= start and types[a] not in (*HUBS, "payroll")]
    if revised:
        pool = [a for a in ids if types[a] not in (*HUBS, "payroll")]
    r.shuffle(pool)
    episodes = []
    groups = []
    count = round(n * r.uniform(0.0085, 0.0115))
    if revised:
        count = round(n * r.uniform(0.0055, 0.008))
    for positive, total in [(True, count), (False, round(count * r.uniform(1.7, 2.4)))]:
        for _ in range(total):
            width = r.choice([2, 2, 3, 3, 4, 5])
            depths = [1] * 12 + [2] * 3 + [3] if revised else [1, 1, 1, 1, 2, 3]
            chains = [[pool.pop() for _ in range(r.choice(depths))] for _ in range(width)]
            collector = pool.pop()
            payers = []
            for _ in range(width):
                idx = next(i for i, x in enumerate(pool) if floor[x] >= 100000)
                payers.append(pool.pop(idx))
            groups.append((positive, chains, collector, payers))
    r.shuffle(groups)
    for positive, chains, collector, payers in groups:
        relays = functools.reduce(operator.iadd, chains, [])
        core = [*relays, collector]
        cohorts["contextual_payers"].extend(payers)
        if not positive:
            cohorts["settlement"].extend(core)
        if r.random() < (0.42 if positive else 0.31):
            for a in r.sample(core, r.randint(2, len(core))):
                devices[a] = devices[collector]
        history = r.random() < (0.32 if positive else 0.68)
        days = r.sample(range(1, 8), r.randint(1, 4)) if history else []
        if revised:
            available = max(opened[a] for a in [*core, *payers])
            days = [d for d in days if cut - (d + 1) * DAY >= available]
        for d in [*days, 0]:
            # Draw lags first, then place all paths inside one local day.
            lags = [
                [r.randint(0, 45)]
                + [
                    max(1, round(r.lognormvariate(2.48 if positive else 3.05, 1)))
                    for _ in chain
                ]
                for chain in chains
            ]
            wait = r.randint(1, 75)
            span = max(map(sum, lags)) + wait
            if span > 1400:
                lags = [[min(180, x) for x in seq] for seq in lags]
                span = max(map(sum, lags)) + wait
            end = r.randint(span + 1, 1440)
            if revised:
                # Draw a local midpoint from a mix of daytime peaks and off-hours.
                for _ in range(20):
                    middle = round(r.gauss(r.choice([560, 780, 850, 1140, 1250]), 160)) % 1440
                    if r.random() < 0.11:
                        middle = r.randrange(1440)
                    if span < middle + span // 2 < 1440:
                        end = middle + span // 2
                        break
            anchor = cut - (d * 1440 + 1440 - end + span) * MIN
            witnesses = []
            received = 0
            for payer, chain, seq in zip(payers, chains, lags, strict=True):
                amount = min(
                    rounded(r, r.lognormvariate(11.5, 1)), floor[payer] // (len(days) + 1)
                )
                at = anchor
                a = payer
                for lag, b in zip(seq, [*chain, collector], strict=True):
                    at += lag * MIN
                    witnesses.append(emit(at, a, b, amount))
                    balance[a] -= amount
                    balance[b] += amount
                    if b == collector:
                        received += amount
                    portion = r.uniform(0.65 if positive else 0.48, 0.995)
                    amount = min(amount, rounded(r, amount * portion))
                    a = b
            exit_id = None
            if r.random() < 0.79:
                value = min(received, rounded(r, received * r.uniform(0.55, 0.99)))
                exit_id = emit(anchor + span * MIN, collector, None, value)
                balance[collector] -= value
                witnesses.append(exit_id)
            if positive and d == 0:
                episodes.append(
                    dict(
                        episode_id=token(),
                        family="relay",
                        payers=payers,
                        collector=collector,
                        relays=relays,
                        core=core,
                        witnesses=witnesses,
                        exit_id=exit_id,
                    )
                )
    # Random observation loss, processing latency, device churn and reference quality
    # are conditional on the feed only. No group or episode is passed to this stage.
    obs.shuffle(payments)
    hidden = []
    posted = []
    links = []
    alternate = {a: token() for a in ids}
    for p in payments:
        if obs.random() < (0.085 if shift else 0.022):
            hidden.append(p)
        else:
            posted.append(p)
        for device in [True, False]:
            a, b = p.sender, p.receiver
            if (not device and not b) or obs.random() > (0.19 if device else 0.16):
                continue
            at = p.occurred_at - obs.randint(-15, 30) * MIN
            if at <= start or at < opened[a] or (b and at < opened[b]):
                continue
            ref = (devices[a] if obs.random() < 0.91 else alternate[a]) if device else refs[b]
            links.append(
                Association(
                    id=token(),
                    account=a,
                    kind="device" if device else "beneficiary",
                    destination=None if device else b,
                    reference=ref,
                    occurred_at=at,
                    available_at=at + latency() * MIN,
                    valid_until=at + obs.randint(1, 18) * DAY,
                    quality=round(obs.uniform(0.35, 1), 3),
                )
            )
    snap = project(accounts, posted, links, cut)
    visible = {p.id for p in snap.payments}
    all_events = {p.id: p for p in payments}
    for e in episodes:
        times = [all_events[w].occurred_at for w in e["witnesses"]]
        e.update(
            start=min(times).isoformat(),
            end=max(times).isoformat(),
            visible=[w for w in e["witnesses"] if w in visible],
        )
    truth = dict(
        snapshot_id=snap.fingerprint(),
        episodes=episodes,
        benign_cohorts={
            k: sorted(set(cohorts[k]) - {a for ep in episodes for a in ep["core"]})
            for k in (*HUBS, "payroll", "settlement", "contextual_payers", "household")
        },
        types=types,
        opening=opening,
        closing=balance,
        declined_35d=declined,
        missing=[p.model_dump(mode="json") for p in hidden],
        late=[p.model_dump(mode="json") for p in posted if p.available_at > cut],
    )
    return snap, truth


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate(s, t):
    """Private audit only. Group simultaneous postings without inferring order."""
    opened = {a.id: a.opened_at for a in s.accounts}
    require(s.fingerprint() == t["snapshot_id"], "Mismatched snapshot")
    money = t["opening"].copy()
    require(
        money.keys() == opened.keys() == t["types"].keys() and min(money.values()) >= 0,
        "Invalid funding",
    )
    visible = {p.id for p in s.payments}
    rows = list(s.payments)
    for k in ("missing", "late"):
        for raw in t[k]:
            p = Payment.model_validate_json(json.dumps(raw))
            require(k != "late" or p.available_at > s.cutoff, "Early late record")
            rows.append(p)
    events = {p.id: p for p in rows}
    require(len(events) == len(rows), "Duplicate posting")
    require(
        len(set((p.sender, p.receiver, p.amount_paise, p.occurred_at) for p in rows))
        == len(rows),
        "Identical payment tuple, inspect before release",
    )
    delta = Counter()
    last = None

    def post():
        for a, v in delta.items():
            money[a] += v
            require(money[a] >= 0, "Negative balance")
        delta.clear()

    for p in sorted(rows, key=lambda x: x.occurred_at):
        at = p.occurred_at
        require(
            s.cutoff - 8 * DAY < at <= s.cutoff
            and opened[p.sender] <= at
            and (not p.receiver or opened[p.receiver] <= at),
            "Invalid posting time",
        )
        if at != last:
            post()
            last = at
        delta[p.sender] -= p.amount_paise
        if p.receiver:
            delta[p.receiver] += p.amount_paise
    post()
    require(money == t["closing"], "Unbalanced ledger")
    used = set()
    for e in t["episodes"]:
        c = e["collector"]
        core = e["relays"] + [c]
        people = core + e["payers"]
        require(
            core == e["core"]
            and len(set(people)) == len(people)
            and not used.intersection(people)
            and len(e["payers"]) >= 2,
            "Invalid roles",
        )
        used.update(people)
        ws = [events[w] for w in e["witnesses"]]
        require([p.id for p in ws if p.id in visible] == e["visible"], "Visibility mismatch")
        by = {p.sender: p for p in ws}
        require(
            len(by) == len(ws)
            and set(by) == set(people) - ({c} if not e["exit_id"] else set()),
            "Unexpected senders",
        )
        times = [p.occurred_at for p in ws]
        require(
            s.cutoff - DAY < min(times) == datetime.fromisoformat(e["start"])
            and max(times) == datetime.fromisoformat(e["end"]),
            "Bad interval",
        )
        seen = set()
        for a in e["payers"]:
            p = by[a]
            require(p.receiver != c, "Missing relay")
            while p.receiver != c:
                b = p.receiver
                require(
                    b in e["relays"] and b not in seen and by[b].occurred_at > p.occurred_at,
                    "Invalid path",
                )
                seen.add(b)
                p = by[b]
            if c in by:
                require(
                    by[c].receiver is None
                    and by[c].id == e["exit_id"]
                    and by[c].occurred_at > p.occurred_at,
                    "Invalid exit",
                )
        require(seen == set(e["relays"]), "Unreachable relay")
    require(not used.intersection(t["benign_cohorts"]["settlement"]), "Control overlap")


def inventory(s, t):
    return dict(
        accounts=len(s.accounts),
        payments=len(s.payments),
        associations=len(s.associations),
        episodes=len(t["episodes"]),
        core_accounts=sum(len(e["core"]) for e in t["episodes"]),
        snapshot_id=t["snapshot_id"],
    )


def audit(dest, design):
    require(
        checksums(dest) == json.loads((dest / "checksums.json").read_bytes()), "Hash mismatch"
    )
    manifest = json.loads((dest / "manifest.json").read_bytes())
    seen = set()
    end = ORIGIN - 36 * DAY
    seeds = set()
    for meta, record in zip(design["worlds"], manifest["worlds"], strict=True):
        key = Path(meta["split"]) / (meta["id"] + ".json")
        s = Snapshot.model_validate_json((dest / "observed" / key).read_bytes())
        t = json.loads((dest / "truth" / key).read_bytes())
        validate(s, t)
        require(
            record == meta | inventory(s, t) and len(s.accounts) == design["n"], "Wrong totals"
        )
        require(
            s.cutoff == datetime.fromisoformat(meta["cutoff"])
            and s.cutoff - 35 * DAY > end
            and meta["seed"] not in seeds,
            "World overlap",
        )
        seeds.add(meta["seed"])
        end = s.cutoff
        nodes = {a.id for a in s.accounts} | {a.reference for a in s.associations}
        require(not seen.intersection(nodes), "Reused identity")
        seen.update(nodes)
    print("Verified pack, temporal separation, IDs, accounting and witnesses", flush=True)


def run(profile, mode):
    if mode != "reserve":
        from analysis.relay_v2.benchmark import baseline

        baseline()
    dest, design = plan(profile)
    if mode == "reserve":
        print("Reserved", profile, len(design["worlds"]))
        return
    started = time.monotonic()
    if mode == "generate":
        manifest = []
        with build(dest) as root:
            for meta in design["worlds"]:
                s, t = population(design["n"], meta)
                validate(s, t)
                key = Path(meta["split"]) / (meta["id"] + ".json")
                out = root / "observed" / key
                out.parent.mkdir(exist_ok=True, parents=True)
                out.write_bytes(s.model_dump_json().encode())
                dump(root / "truth" / key, t)
                manifest.append(meta | inventory(s, t))
                print(meta["id"], meta["split"], len(s.payments), flush=True)
                del s, t
            dump(
                root / "manifest.json",
                dict(generator="relay-v2", profile=profile, synthetic=True, worlds=manifest),
            )
    audit(dest, design)
    stats = json.loads((dest / "manifest.json").read_bytes())["worlds"]
    print(
        {
            k: sum(w[k] for w in stats)
            for k in ("accounts", "payments", "associations", "episodes", "core_accounts")
        }
    )
    print(
        round(time.monotonic() - started, 2),
        "seconds",
        sum(p.stat().st_size for p in dest.rglob("*") if p.is_file()),
        "bytes",
        getattr(psutil.Process().memory_info(), "peak_wset", "unavailable"),
        "peak bytes",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("mode", choices=["reserve", "generate", "verify"])
    args = parser.parse_args()
    run(args.profile, args.mode)
