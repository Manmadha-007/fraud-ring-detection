"""Scorer-visible synthetic data only. Never import truth or generation metadata here."""

import hashlib
from datetime import UTC, datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)
    id: str = Field(min_length=1)

    @field_validator("*")
    @classmethod
    def utc(cls, value: object) -> object:
        if isinstance(value, datetime) and value.utcoffset() != UTC.utcoffset(None):
            raise ValueError("UTC required")
        return value


class Account(Record):
    opened_at: datetime


class Observation(Record):
    occurred_at: datetime
    available_at: datetime

    @model_validator(mode="after")
    def timing(self) -> Self:
        if self.available_at < self.occurred_at:
            raise ValueError("Observation available before occurrence")
        return self


class Payment(Observation):
    kind: Literal["transfer", "exit"]
    sender: str
    receiver: str | None
    amount_paise: int = Field(gt=0)
    currency: Literal["INR"] = "INR"
    status: Literal["settled"] = "settled"

    @model_validator(mode="after")
    def direction(self) -> Self:
        if (self.kind == "exit") != (self.receiver is None) or self.sender == self.receiver:
            raise ValueError("Invalid payment endpoints")
        return self


class Association(Observation):
    kind: Literal["device", "beneficiary"]
    account: str
    provider: str = "synthetic-payments"
    reference: str = Field(min_length=1)
    destination: str | None = None
    quality: float = Field(ge=0, le=1)
    valid_until: datetime

    @model_validator(mode="after")
    def role(self) -> Self:
        if self.kind == "device" and self.destination is not None:
            raise ValueError("A device is not a transfer")
        if self.valid_until <= self.occurred_at:
            raise ValueError("Invalid association interval")
        return self


def unique[T: Record](items: list[T]) -> list[T]:
    found: dict[str, T] = {}
    for item in items:
        if found.setdefault(item.id, item) != item:
            raise ValueError("Conflicting records for one ID")
    return list(found.values())


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    schema_version: Literal[1] = 1
    source: Literal["synthetic-inr"] = "synthetic-inr"
    cutoff: datetime
    accounts: tuple[Account, ...]
    payments: tuple[Payment, ...]
    associations: tuple[Association, ...]

    @model_validator(mode="after")
    def integrity(self) -> Self:
        if self.cutoff.utcoffset() != UTC.utcoffset(None):
            raise ValueError("UTC cutoff required")
        opened = {a.id: a.opened_at for a in self.accounts}
        if len(opened) != len(self.accounts) or any(t > self.cutoff for t in opened.values()):
            raise ValueError("Invalid account set")
        ids: set[str] = set()
        events: tuple[Payment | Association, ...] = (*self.payments, *self.associations)
        for event in events:
            if event.id in ids or event.available_at > self.cutoff:
                raise ValueError("Repeated ID or unavailable observation")
            ids.add(event.id)
            if isinstance(event, Payment):
                endpoints = (event.sender, event.receiver)
            else:
                endpoints = (event.account, event.destination)
                if event.valid_until <= self.cutoff:
                    raise ValueError("Expired association")
            for node in endpoints:
                if node is not None and (
                    node not in opened or opened[node] > event.occurred_at
                ):
                    raise ValueError("Unknown or unopened account")
        # Direct imports and projected snapshots must share the same wire order.
        object.__setattr__(self, "accounts", tuple(sorted(self.accounts, key=lambda a: a.id)))
        for field in ("payments", "associations"):
            ordered = sorted(getattr(self, field), key=lambda e: (e.occurred_at, e.id))
            object.__setattr__(self, field, tuple(ordered))
        return self

    def fingerprint(self) -> str:
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


def project(
    accounts: list[Account], payments: list[Payment], links: list[Association], cutoff: datetime
) -> Snapshot:
    """Canonical tie order is for display only. It conveys no causal sequence."""
    return Snapshot(
        cutoff=cutoff,
        accounts=tuple(unique([a for a in accounts if a.opened_at <= cutoff])),
        payments=tuple(unique([p for p in payments if p.available_at <= cutoff])),
        associations=tuple(
            unique([a for a in links if a.available_at <= cutoff < a.valid_until])
        ),
    )
