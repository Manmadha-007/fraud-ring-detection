"""Select a historical cycle, then attach an isolated synthetic payer for replay."""

from collections import defaultdict
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel

from ring_review.graph import investigate
from ring_review.scenarios.records import Account, Payment, Snapshot

SOURCE = "4d59936fedcaa0daa2360fa1e28e5e83d5b75e8583e85da20c7689f028c08f40"
REPLAY_PATH = Path("data/recipient-v1.json")


class Replay(BaseModel):
    payer: str
    recipient: str
    names: dict[str, str]
    source: str = "relay-v1 · world 04"
    fingerprint: str


def recipient(view: Snapshot) -> str:
    evidence = investigate(view, {a.id for a in view.accounts})
    for cycle in evidence.cycles:
        members = {p.sender for p in cycle}
        if len(members) < 3:
            continue
        for group in evidence.candidates:
            shared = members.intersection(group)
            if len(shared) >= 2:
                return next(p.sender for p in reversed(cycle) if p.sender in shared)
    raise ValueError("No supported historical recipient")


def select_neighborhood(source: Snapshot) -> Snapshot:
    recent = [p for p in source.payments if p.occurred_at > source.cutoff - timedelta(days=1)]
    incoming: dict[str, list[Payment]] = defaultdict(list)
    for end in recent:
        if end.receiver is None:
            continue
        for mid in incoming[end.sender]:
            for start in incoming[mid.sender]:
                if start.sender != end.receiver or not (
                    start.occurred_at < mid.occurred_at < end.occurred_at
                ):
                    continue
                nodes = {start.sender, mid.sender, end.sender}
                for _ in range(2):
                    neighbors = [p for p in recent if p.sender in nodes or p.receiver in nodes]
                    nodes.update(p.sender for p in neighbors)
                    nodes.update(p.receiver for p in neighbors if p.receiver)
                if len(nodes) > 40:
                    continue
                view = Snapshot(
                    cutoff=source.cutoff,
                    accounts=tuple(a for a in source.accounts if a.id in nodes),
                    payments=tuple(neighbors),
                    associations=tuple(
                        link
                        for link in source.associations
                        if link.account in nodes
                        and (not link.destination or link.destination in nodes)
                        and any(
                            other.account != link.account
                            and other.account in nodes
                            and (other.provider, other.kind, other.reference)
                            == (link.provider, link.kind, link.reference)
                            for other in source.associations
                        )
                    ),
                )
                try:
                    recipient(view)
                except ValueError:
                    continue
                return view
        incoming[end.receiver].append(end)
    raise ValueError("No supported historical cycle")


def fresh(view: Snapshot) -> tuple[Snapshot, Replay]:
    target = recipient(view)
    payer = Account(id=uuid4().hex, opened_at=view.cutoff)
    labels = {a.id: f"Account {i:02}" for i, a in enumerate(view.accounts, 1)}
    labels[payer.id] = "X · New payer"
    labels[target] = "C · Recipient"
    return (
        Snapshot(
            cutoff=view.cutoff,
            accounts=(*view.accounts, payer),
            payments=view.payments,
            associations=view.associations,
        ),
        Replay(payer=payer.id, recipient=target, names=labels, fingerprint=view.fingerprint()),
    )
