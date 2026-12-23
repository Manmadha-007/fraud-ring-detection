"""Single-process simulated ledger. The caller serializes mutations."""

from datetime import UTC, datetime, timedelta
from typing import Literal, Self
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ring_review.exposure import DEFAULT_EXPOSURE, Exposure, ExposurePolicy, propagate
from ring_review.graph import Evidence, investigate
from ring_review.model import ModelInfo, ModelProvider
from ring_review.scenarios.records import Payment, Snapshot, project


class Input(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class RequestPayment(Input):
    request_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    sender: str = Field(min_length=1, max_length=128)
    receiver: str = Field(min_length=1, max_length=128)
    amount_paise: int = Field(gt=0, le=10**10)
    currency: Literal["INR"] = "INR"


class Policy(Input):
    verify: int = Field(default=50, ge=1, le=99)
    hold: int = Field(default=85, ge=2, le=100)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.verify >= self.hold:
            raise ValueError("Thresholds must increase")
        return self


class Assessment(Input):
    exposures: dict[str, Exposure] = Field(default_factory=dict)
    exposure_policy: ExposurePolicy | None = None
    assessed_at: datetime | None = None
    model: ModelInfo
    policy: Policy
    snapshot_id: str
    cutoff: datetime
    evidence: Evidence
    account_scores: dict[str, float]
    contributors: tuple[str, ...]
    priority: float
    reason: str
    decision: Literal["allow", "verify", "hold"]


class VerificationRecord(Input):
    transaction_id: str
    account_id: str
    recorded_at: datetime
    capture_status: Literal["submitted", "skipped", "removed"]
    outcome: Literal["awaiting_confirmation", "approved", "declined"]
    expires_at: datetime | None = None


class Attempt(Input):
    verification: VerificationRecord | None = None
    id: str
    payment: RequestPayment
    status: Literal["pending", "verification_required", "held", "settled", "declined", "failed"]
    assessment: Assessment | None = None
    settled_at: datetime | None = None
    initiated_at: datetime | None = None
    completed_at: datetime | None = None


class Decision(Input):
    disposition: Literal["confirm", "dismiss"]
    reason: Literal["ordered_transfers", "expected_activity", "insufficient_evidence"]


class Review(Input):
    decision: Decision
    actor: str = "simulated-investigator"
    recorded_at: datetime


def assess(
    view: Snapshot,
    payment: RequestPayment,
    model: ModelProvider,
    policy: Policy,
    attempts: dict[str, Attempt] | None = None,
    exposure_policy: ExposurePolicy = DEFAULT_EXPOSURE,
) -> Assessment:
    now = datetime.now(UTC)
    network = investigate(view, {a.id for a in view.accounts})
    features = propagate(view, network, attempts or {}, exposure_policy, now)
    exposures = {k: features[k] for k in (payment.sender, payment.receiver) if k in features}
    evidence = investigate(view, {payment.sender, payment.receiver})
    scores = {key: 100 * value for key, value in model.predict(view).items()}
    contributors: tuple[str, ...] = (payment.sender,)
    priority = scores[payment.sender]
    reason = "sender score"
    for group in evidence.candidates:
        if payment.sender not in group:
            continue
        top = tuple(sorted(group, key=lambda a: (-scores[a], a))[:2])
        pooled = sum(scores[a] for a in top) / 2
        if pooled >= priority:
            contributors = top
            priority = pooled
            reason = "top two core scores on converging paths"
    if any(any(e.sender == payment.sender for e in cycle) for cycle in evidence.cycles):
        priority = max(priority, float(policy.verify))
        reason = "ordered cycle involving sender requires verification"
    # Score the attempt, never reassign a recipient's risk to the payer.
    for cycle in evidence.cycles:
        members = {edge.sender for edge in cycle}
        if payment.receiver not in members or len(members) < 3:
            continue
        if not any(
            payment.receiver in group and len(members.intersection(group)) >= 2
            for group in evidence.candidates
        ):
            continue
        recipient_priority = max(scores[payment.receiver], float(policy.verify))
        if recipient_priority >= priority:
            priority = recipient_priority
            contributors = (payment.receiver,)
            reason = (
                "Recipient appears in a time-ordered cycle and converging transfers. "
                "The payment requires at least verification."
            )
        break
    if scores[payment.receiver] > priority:
        priority = scores[payment.receiver]
        contributors = (payment.receiver,)
        reason = "receiver score"
    for cycle in network.cycles:
        if (
            any(tuple(p.id for p in cycle) == hit.cycle for hit in exposures.values())
            and cycle not in evidence.cycles
        ):
            evidence.cycles.append(cycle)
    evidence.truncated |= network.truncated
    for key, hit in exposures.items():
        role = "Sender" if key == payment.sender else "Receiver"
        # A contact may trigger verification, never a hold without independent evidence.
        adjusted = min(float(policy.verify), scores[key] + exposure_policy.bonus * hit.strength)
        if len(hit.path) == 1 and exposure_policy.verify_direct:
            adjusted = float(policy.verify)
            detail = f"{role} has direct candidate cycle exposure. Verification required."
        else:
            detail = f"{role} has network exposure at distance {len(hit.path)}."
        if adjusted >= priority:
            priority = adjusted
            contributors = (key,)
            reason = detail
    return Assessment(
        exposures=exposures,
        exposure_policy=exposure_policy,
        assessed_at=now,
        model=model.info,
        policy=policy,
        snapshot_id=view.fingerprint(),
        cutoff=view.cutoff,
        evidence=evidence,
        contributors=contributors,
        account_scores={
            a: scores[a] for a in {payment.sender, payment.receiver, *contributors}
        },
        priority=priority,
        reason=reason,
        decision="hold"
        if priority >= policy.hold
        else "verify"
        if priority >= policy.verify
        else "allow",
    )


class Conflict(Exception):
    pass


class Ledger:
    def __init__(
        self,
        view: Snapshot,
        model: ModelProvider,
        policy: Policy,
        exposure_policy: ExposurePolicy = DEFAULT_EXPOSURE,
    ):
        self.exposure_policy = exposure_policy
        self.view = view
        self.model = model
        self.policy = policy
        self.attempts: dict[str, Attempt] = {}
        self.requests: dict[str, str] = {}
        self.reviews: dict[str, Review] = {}
        self.prediction: Literal["idle", "complete", "failed"] = "idle"

    def settle(self, item: Attempt) -> Attempt:
        at = self.view.cutoff + timedelta(microseconds=1)
        p = item.payment
        event = Payment(
            id=item.id,
            kind="transfer",
            sender=p.sender,
            receiver=p.receiver,
            amount_paise=p.amount_paise,
            occurred_at=at,
            available_at=at,
        )
        self.view = project(
            list(self.view.accounts),
            [*self.view.payments, event],
            list(self.view.associations),
            at,
        )
        return item.model_copy(
            update={"status": "settled", "settled_at": at, "completed_at": datetime.now(UTC)}
        )

    def initiate(self, p: RequestPayment) -> Attempt:
        return self.complete(self.begin(p))

    def begin(self, p: RequestPayment) -> Attempt:
        if p.request_id in self.requests:
            prior = self.attempts[self.requests[p.request_id]]
            if prior.payment != p:
                raise Conflict
            return prior
        if p.sender == p.receiver or not {p.sender, p.receiver} <= {
            a.id for a in self.view.accounts
        }:
            raise ValueError("Invalid endpoints")
        if any(attempt.status == "pending" for attempt in self.attempts.values()):
            raise Conflict
        if len(self.requests) >= 200:
            raise Conflict
        item = Attempt(
            id=uuid4().hex, payment=p, status="pending", initiated_at=datetime.now(UTC)
        )
        self.attempts[item.id] = item
        self.requests[p.request_id] = item.id
        return item

    def complete(self, item: Attempt, *, confirm_routine: bool = False) -> Attempt:
        item = self.attempts[item.id]
        if item.status != "pending":
            return item
        p = item.payment
        try:
            result = assess(
                self.view, p, self.model, self.policy, self.attempts, self.exposure_policy
            )
        except Exception:
            self.prediction = "failed"
            self.attempts[item.id] = item.model_copy(update={"status": "failed"})
            return self.attempts[item.id]
        self.prediction = "complete"
        item = item.model_copy(update={"assessment": result})
        if result.decision == "allow" and not confirm_routine:
            item = self.settle(item)
        else:
            item = item.model_copy(
                update={
                    "status": "held" if result.decision == "hold" else "verification_required"
                }
            )
        self.attempts[item.id] = item
        return item

    def verify(self, key: str, approve: bool) -> Attempt:
        item = self.attempts[key]
        if item.status != "verification_required":
            raise Conflict
        self.attempts[key] = (
            self.settle(item) if approve else item.model_copy(update={"status": "declined"})
        )
        return self.attempts[key]

    def alerts(self) -> list[str]:
        return [
            k
            for k, v in self.attempts.items()
            if v.assessment and v.assessment.decision != "allow"
        ]

    def review(
        self, key: str, decision: Decision, actor: str = "simulated-investigator"
    ) -> Review:
        if key not in self.alerts():
            raise KeyError(key)
        if key in self.reviews:
            if self.reviews[key].decision != decision:
                raise Conflict
            return self.reviews[key]
        self.reviews[key] = Review(
            decision=decision, actor=actor, recorded_at=datetime.now(UTC)
        )
        return self.reviews[key]
