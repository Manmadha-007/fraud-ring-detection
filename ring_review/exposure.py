"""Bounded temporal exposure, independent of the inference provider and ledger balances."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

from ring_review.graph import Evidence
from ring_review.scenarios.records import Snapshot

if TYPE_CHECKING:
    from ring_review.payments import Attempt


class ExposurePolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)
    hops: int = Field(default=2, ge=0, le=3)
    direction: Literal["both", "incoming", "outgoing"] = "both"
    half_life_hours: float = Field(default=12, ge=0.01, le=720)
    attenuation: float = Field(default=0.5, ge=0, le=1)
    minimum: float = Field(default=0.2, gt=0, le=1)
    settled: float = Field(default=1.0, ge=0, le=1)
    verification_required: float = Field(default=0.6, ge=0, le=1)
    held: float = Field(default=0.35, ge=0, le=1)
    verify_direct: bool = True
    bonus: float = Field(default=15, ge=0, le=100)


DEFAULT_EXPOSURE = ExposurePolicy()


class Contact(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: str
    sender: str
    receiver: str
    status: Literal["settled", "verification_required", "held"]
    at: datetime


class Exposure(BaseModel):
    model_config = ConfigDict(frozen=True)
    member: str
    cycle: tuple[str, ...]
    path: tuple[Contact, ...]
    strength: float


def propagate(
    view: Snapshot,
    evidence: Evidence,
    attempts: Mapping[str, Attempt],
    policy: ExposurePolicy,
    now: datetime,
) -> dict[str, Exposure]:
    if not policy.hops or not evidence.cycles:
        return {}
    # Anchor synthetic event time to the first live interaction. A ledger settlement
    # advances its snapshot by only one microsecond, so use UTC for actual demo age.
    anchor = min((a.initiated_at for a in attempts.values() if a.initiated_at), default=now)
    times = {p.id: anchor - (view.cutoff - p.occurred_at) for p in view.payments}
    # The ledger records strictly ordered settlement times even when multiple
    # payments share a wall-clock tick. Use that order for causality, UTC for decay.
    order = {p.id: p.occurred_at for p in view.payments}
    contacts: list[Contact] = []
    for p in view.payments:
        if p.receiver is None:
            continue
        live = attempts.get(p.id)
        if live and live.completed_at:
            times[p.id] = live.completed_at
        contacts.append(
            Contact(
                id=p.id, sender=p.sender, receiver=p.receiver, status="settled", at=times[p.id]
            )
        )
    for a in attempts.values():
        status = a.status
        if (status == "held" or status == "verification_required") and a.initiated_at:
            contacts.append(
                Contact(
                    id=a.id,
                    sender=a.payment.sender,
                    receiver=a.payment.receiver,
                    status=status,
                    at=a.initiated_at,
                )
            )

    # Start only at a completed, ordered candidate cycle. Never promote a neighbor
    # to a new seed. Keep the strongest time-respecting path per account and depth.
    seeds: dict[str, tuple[datetime, tuple[str, ...]]] = {}
    for cycle in evidence.cycles:
        if len(cycle) < 3:
            continue
        closed = cycle[-1].occurred_at
        if any(times[p.id] > now for p in cycle):
            continue
        for p in cycle:
            if p.sender not in seeds or closed < seeds[p.sender][0]:
                seeds[p.sender] = (closed, tuple(edge.id for edge in cycle))
    layers: list[dict[str, Exposure]] = [{} for _ in range(policy.hops + 1)]
    direct: dict[str, Exposure] = {}
    contacts.sort(key=lambda edge: order.get(edge.id, view.cutoff))
    for edge in contacts:
        age = (now - edge.at).total_seconds() / 3600
        if age < 0:
            continue
        weight = getattr(policy, edge.status) * 2 ** (-age / policy.half_life_hours)
        if weight < policy.minimum:
            continue
        # Direction describes the neighbor's relationship to the exposed account.
        for source, target, direction in (
            (edge.sender, edge.receiver, "incoming"),
            (edge.receiver, edge.sender, "outgoing"),
        ):
            if target in seeds or policy.direction not in ("both", direction):
                continue
            if source in seeds:
                closed, ids = seeds[source]
                if edge.status == "settled":
                    if order[edge.id] <= closed:
                        continue
                elif edge.at <= max(times[k] for k in ids):
                    continue
                hit = Exposure(member=source, cycle=ids, path=(edge,), strength=weight)
                if target not in direct or weight > direct[target].strength:
                    direct[target] = hit
                if edge.status == "settled":
                    layers[1][target] = hit
            elif edge.status == "settled":
                for depth in range(2, policy.hops + 1):
                    prior = layers[depth - 1].get(source)
                    if not prior or order[prior.path[-1].id] >= order[edge.id]:
                        continue
                    if any(target in (p.sender, p.receiver) for p in prior.path):
                        continue
                    strength = prior.strength * weight * policy.attenuation
                    old = layers[depth].get(target)
                    if strength >= policy.minimum and (not old or strength > old.strength):
                        layers[depth][target] = Exposure(
                            member=prior.member,
                            cycle=prior.cycle,
                            path=(*prior.path, edge),
                            strength=strength,
                        )
    # Prefer the shortest active path, even when a longer one carries more weight.
    for layer in layers[2:]:
        for account, hit in layer.items():
            direct.setdefault(account, hit)
    return direct
