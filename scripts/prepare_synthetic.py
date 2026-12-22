"""Generate independent, labelled synthetic INR worlds. No model or cloud access."""

import json
import random
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from ring_review.scenarios.records import Account, Association, Payment, Snapshot, project
from scripts.pack import DATA, build, dump

TEACHING = datetime(2026, 1, 15, 10, tzinfo=UTC)
DAY = timedelta(days=1)
MIN = timedelta(minutes=1)


@dataclass(frozen=True)
class Group:
    payers: list[str]
    relays: list[str]
    collector: str
    positive: bool
    shared: bool
    repeat_days: int
    extra: list[str] = field(default_factory=list)

    @property
    def core(self) -> list[str]:
        return [*self.relays, *self.extra, self.collector]


@dataclass
class Episode:
    relays: list[str]
    collector: str
    payers: list[str]
    witnesses: list[str]
    start: datetime
    end: datetime

    def validate_paths(self, events: dict[str, Payment]) -> None:
        """Relay v1 has independent payer chains converging before one recorded exit."""
        roles = [*self.payers, *self.relays, self.collector]
        if len(self.payers) < 2 or len(self.relays) < 2 or len(set(roles)) != len(roles):
            raise ValueError("Require distinct payers, relays and collector")
        if (
            len(set(self.witnesses)) != len(self.witnesses)
            or not set(self.witnesses) <= events.keys()
        ):
            raise ValueError("Repeated or unknown witness")
        outgoing = {events[k].sender: events[k] for k in self.witnesses}
        if len(outgoing) != len(self.witnesses) or set(outgoing) != set(roles):
            raise ValueError("Expected one witness per sender")
        exit_event = outgoing[self.collector]
        if exit_event.kind != "exit" or exit_event.occurred_at != self.end:
            raise ValueError("Episode must end at collector exit")
        if min(outgoing[p].occurred_at for p in self.payers) != self.start:
            raise ValueError("Episode must start at first receipt")
        remaining = set(self.relays)
        for payer in self.payers:
            event = outgoing[payer]
            if event.receiver == self.collector:
                raise ValueError("Payer must pass through a relay")
            while event.receiver != self.collector:
                node = event.receiver
                if node is None or node not in remaining:
                    raise ValueError("Invalid or reused relay")
                remaining.remove(node)
                onward = outgoing[node]
                if event.occurred_at >= onward.occurred_at:
                    raise ValueError("Relay needs receipt before forwarding")
                event = onward
            if event.occurred_at >= self.end:
                raise ValueError("Collector must receive before exit")
        if remaining:
            raise ValueError("Disconnected relay")


@dataclass
class Truth:
    episodes: list[Episode] = field(default_factory=list)
    benign_cohorts: dict[str, list[str]] = field(default_factory=dict)

    def cohort(self, name: str, members: list[str]) -> None:
        self.benign_cohorts.setdefault(name, []).extend(members)

    def validate(self, view: Snapshot) -> None:
        ids = {a.id for a in view.accounts}
        events = {p.id: p for p in view.payments}
        members: set[str] = set()
        benign = {a for group in self.benign_cohorts.values() for a in group}
        if not benign <= ids:
            raise ValueError("Unknown benign account")
        for episode in self.episodes:
            core = {*episode.relays, episode.collector}
            if not core <= ids or core & (benign | members):
                raise ValueError("Conflicting episode roles")
            members.update(core)
            if not view.cutoff - DAY < episode.start < episode.end <= view.cutoff:
                raise ValueError("Episode outside observation window")
            episode.validate_paths(events)
            if not set(episode.payers) <= benign:
                raise ValueError("Contextual payers must remain benign")


class World:
    def __init__(self, seed: int, cutoff: datetime, size: int):
        self.rng = random.Random(seed)  # noqa: S311 - reproducible simulations only
        self.cutoff = cutoff
        self.people = [self.token() for _ in range(size)]
        self.accounts = [
            Account(id=a, opened_at=cutoff - DAY * self.rng.randint(10, 900))
            for a in self.people
        ]
        self.payments: list[Payment] = []
        self.links: list[Association] = []
        self.truth = Truth()

    def token(self) -> str:
        return self.rng.randbytes(12).hex()

    def pay(
        self, at: datetime, sender: str, receiver: str | None, amount: int, delay: int = 0
    ) -> Payment:
        p = Payment(
            id=self.token(),
            kind="transfer" if receiver else "exit",
            occurred_at=at,
            available_at=at + delay * MIN,
            sender=sender,
            receiver=receiver,
            amount_paise=amount,
        )
        self.payments.append(p)
        return p

    def link(
        self,
        at: datetime,
        account: str,
        ref: str,
        quality: float,
        destination: str | None = None,
    ) -> None:
        self.links.append(
            Association(
                id=self.token(),
                kind="beneficiary" if destination else "device",
                account=account,
                reference=ref,
                quality=quality,
                destination=destination,
                occurred_at=at,
                available_at=at,
                valid_until=at + 30 * DAY,
            )
        )

    def snapshot(self, at: datetime | None = None) -> Snapshot:
        return project(self.accounts, self.payments, self.links, at or self.cutoff)

    def relay(self, g: Group, teaching: bool = False) -> None:
        r = self.rng
        start = self.cutoff - MIN * (60 if teaching else r.randint(180, 1350))
        shared_ref, beneficiary = self.token(), self.token()
        events: list[Payment] = []
        total = 0
        for i, (payer, relay) in enumerate(zip(g.payers, g.relays, strict=True)):
            receipt = start + MIN * (i * 2 if teaching else r.randint(0, 10))
            if teaching:
                amount, onward, delay = [(48000, 44000, 6), (52000, 46000, 27)][i]
            else:
                amount = r.randint(200, 8500) * 100
                fast = r.random() < (0.74 if g.positive else 0.42)
                delay = r.randint(1, 15) if fast else r.randint(16, 85)
                onward = amount * r.randint(75 if g.positive else 57, 99) // 100
            sent = receipt + delay * MIN
            events.append(self.pay(receipt, payer, relay, amount))
            if i == 0 and g.extra:
                events.append(self.pay(sent, relay, g.extra[0], onward))
                last = g.extra[0]
                sent += MIN * r.randint(2, 9)
                onward = onward * 98 // 100
            else:
                last = relay
            events.append(self.pay(sent, last, g.collector, onward))
            total += onward
            quality = 0.75 if teaching else r.randint(30, 100) / 100
            self.link(receipt - MIN, relay, shared_ref if g.shared else self.token(), quality)
            self.link(sent, last, beneficiary, 1.0, g.collector)
        exit_at = (
            start + 40 * MIN
            if teaching
            else max(p.occurred_at for p in events) + r.randint(2, 35) * MIN
        )
        events.append(
            self.pay(
                exit_at,
                g.collector,
                None,
                85000 if teaching else total * r.randint(70, 100) // 100,
            )
        )
        for d in range(1, g.repeat_days + 1):
            factor = 100 if teaching else r.randint(80, 120)
            shift = d * DAY if teaching else d * DAY + r.randint(-25, 25) * MIN
            for event in events:
                self.pay(
                    event.occurred_at - shift,
                    event.sender,
                    event.receiver,
                    event.amount_paise * factor // 100,
                )
        self.truth.cohort("contextual_payers", g.payers)
        if g.positive:
            self.truth.episodes.append(
                Episode(
                    [*g.relays, *g.extra],
                    g.collector,
                    g.payers,
                    [p.id for p in events],
                    min(p.occurred_at for p in events),
                    exit_at,
                )
            )
        else:
            self.truth.cohort("settlement", g.core)
            if g.shared:
                self.truth.cohort("shared_terminal", g.relays)


def teaching_views() -> tuple[World, World]:
    mixed = World(17, TEACHING, 18)
    people = mixed.people
    ring = Group(people[:2], people[2:4], people[4], True, True, 1)
    settlement = Group(people[5:7], people[7:9], people[9], False, False, 4)
    mixed.relay(settlement, teaching=True)
    customers = people[10:]
    mixed.truth.cohort("merchant_customers", customers)
    mixed.truth.cohort("merchant", [settlement.collector])
    for i, customer in enumerate(customers):
        mixed.pay(TEACHING - (120 - i) * MIN, customer, settlement.collector, 10000)
    mixed.pay(TEACHING - 10 * MIN, customers[0], settlement.collector, 17500, delay=15)
    clean = World(17, TEACHING, 0)
    clean.people = people[5:]
    clean.accounts = mixed.accounts[5:]
    clean.payments = mixed.payments.copy()
    clean.links = mixed.links.copy()
    clean.truth.benign_cohorts = {k: v.copy() for k, v in mixed.truth.benign_cohorts.items()}
    mixed.relay(ring, teaching=True)
    return mixed, clean


def population(seed: int, cutoff: datetime) -> World:
    w = World(seed, cutoff, 1000)
    r = w.rng
    pool = w.people.copy()
    # Assign all roles before emitting payments. No flags enter the observation schema.
    groups: list[Group] = []
    for positive, number in ((True, r.randint(5, 9)), (False, r.randint(12, 20))):
        for j in range(number):
            k = r.choice((2, 2, 3, 4))
            shared = (j == 0) if j < 2 else r.random() < (0.6 if positive else 0.25)
            days = r.choice([0, 0, 1, 1, 2, 3, 4] if positive else [0, 1, 2, 3, 4, 4, 4])
            groups.append(
                Group(
                    [pool.pop() for _ in range(k)],
                    [pool.pop() for _ in range(k)],
                    pool.pop(),
                    positive,
                    shared,
                    days,
                    [pool.pop()] if r.random() < 0.25 else [],
                )
            )
    r.shuffle(groups)
    hubs = ["merchant", "ecommerce", "subscription", "payroll", "payment_processor"]
    hub_ids = {name: pool.pop() for name in hubs}
    families = [[pool.pop() for _ in range(3)] for _ in range(8)]
    for g in groups:
        w.relay(g)
    for name, node in hub_ids.items():
        w.truth.cohort(name, [node])
        customers = r.sample(pool, r.randint(35, 85))
        for customer in customers:
            for day in (0, r.randint(1, 6)):
                at = cutoff - day * DAY - r.randint(5, 1400) * MIN
                if name == "payroll":
                    w.pay(at, node, customer, r.randint(12000, 65000) * 100)
                else:
                    amount = 299 if name == "subscription" else r.randint(25, 4500)
                    w.pay(at, customer, node, amount * 100)
        if name != "payroll":
            w.pay(cutoff - 3 * MIN, node, None, r.randint(3500, 7500) * 100)
    for family in families:
        w.truth.cohort("household", family)
        device = w.token()
        for member in family:
            w.link(cutoff - DAY, member, device, r.randint(40, 100) / 100)
            w.pay(
                cutoff - r.randint(5, 1400) * MIN,
                member,
                r.choice(pool),
                r.randint(40, 500) * 100,
            )
    # Ordinary activity also touches core accounts. Keep reference and device evidence
    # available on both legitimate and suspicious paths.
    for node in w.people:
        if r.random() < 0.8:
            w.link(cutoff - 2 * DAY, node, w.token(), r.randint(30, 100) / 100)
    refs = {a: w.token() for a in w.people}
    for _ in range(r.randint(3700, 5100)):
        sender, receiver = r.sample(w.people, 2)
        at = cutoff - r.randint(10, 8 * 1440 - 1) * MIN
        amount = r.randint(15, 4500) * 100
        w.pay(at, sender, receiver, amount, delay=r.randint(0, 8))
        if r.random() < 0.18:
            w.link(at, sender, refs[receiver], 1.0, receiver)
    return w


Split = Literal["teaching", "train", "validation", "test"]


def export(root: Path, name: str, split: Split, seed: int, w: World) -> dict[str, object]:
    view = w.snapshot()
    w.truth.validate(view)
    base = root / "observed" / split
    base.mkdir(exist_ok=True, parents=True)
    (base / f"{name}.json").write_bytes(view.model_dump_json().encode())
    episodes = [
        {
            **asdict(ep),
            "episode_id": f"{name}-{i:03d}",
            "start": ep.start.isoformat(),
            "end": ep.end.isoformat(),
            "core": [*ep.relays, ep.collector],
        }
        for i, ep in enumerate(w.truth.episodes, 1)
    ]
    dump(
        root / "truth" / split / f"{name}.json",
        {
            "snapshot_id": view.fingerprint(),
            "episodes": episodes,
            "benign_cohorts": w.truth.benign_cohorts,
        },
    )
    return {
        "id": name,
        "split": split,
        "snapshot_id": view.fingerprint(),
        "seed": seed,
        "cutoff": view.cutoff.isoformat(),
        "accounts": len(view.accounts),
        "payments": len(view.payments),
        "associations": len(view.associations),
        "episodes": len(episodes),
        "core_accounts": sum(len(ep.relays) + 1 for ep in w.truth.episodes),
    }


def generate(root: Path) -> None:
    rows = []
    mixed, settlement = teaching_views()
    for name, w in (("mixed", mixed), ("settlement-only", settlement)):
        rows.append(export(root, name, "teaching", 17, w))
    # The delayed payment becomes visible only in the later teaching replay.
    delayed = [p.model_dump(mode="json") for p in mixed.payments if p.available_at > TEACHING]
    dump(root / "replay" / "late.json", delayed)
    seen = set(mixed.people)
    for i in range(30):
        split: Split = "train" if i < 18 else "validation" if i < 24 else "test"
        seed = 17000 + i
        w = population(seed, datetime(2025, 1, 10, 10, tzinfo=UTC) + 10 * i * DAY)
        if seen.intersection(w.people):
            raise ValueError("Account overlap")
        seen.update(w.people)
        rows.append(export(root, f"world-{i + 1:02d}", split, seed, w))
    dump(root / "manifest.json", {"generator": "relay-v1", "synthetic": True, "worlds": rows})


if __name__ == "__main__":
    destination = DATA / "relay-v1"
    with build(destination) as output:
        generate(output)
    print(json.loads((destination / "manifest.json").read_text())["generator"], destination)
