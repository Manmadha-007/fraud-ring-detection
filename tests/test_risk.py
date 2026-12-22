import unittest
from datetime import timedelta
from typing import Literal

from ring_review.demo import scenario
from ring_review.model import MockModelProvider
from ring_review.payments import Ledger, Policy, RequestPayment
from ring_review.scenarios.records import Association, Snapshot


def transfer(sender: str, receiver: str) -> RequestPayment:
    return RequestPayment(
        request_id=sender + receiver, sender=sender, receiver=receiver, amount_paise=100
    )


class Risk(unittest.TestCase):
    def test_shared_context_cannot_trigger_hold(self) -> None:
        view = scenario("empty")
        kinds: tuple[Literal["device", "beneficiary"], ...] = ("device", "beneficiary")
        links = tuple(
            Association(
                id=kind + account,
                kind=kind,
                account=account,
                reference="common",
                quality=1.0,
                occurred_at=view.cutoff,
                available_at=view.cutoff,
                valid_until=view.cutoff + timedelta(days=1),
            )
            for kind in kinds
            for account in "ab"
        )
        ledger = Ledger(
            Snapshot(
                cutoff=view.cutoff, accounts=view.accounts, payments=(), associations=links
            ),
            MockModelProvider(),
            Policy(),
        )
        item = ledger.initiate(transfer("a", "b"))
        self.assertEqual(item.status, "settled")
        if item.assessment is None:
            self.fail("Missing risk assessment")
        self.assertEqual(len(item.assessment.evidence.shared), 4)
        self.assertFalse(item.assessment.evidence.candidates)

    def test_cycle_requires_verification_only_after_settlement(self) -> None:
        ledger = Ledger(scenario("empty"), MockModelProvider(), Policy())
        for a, b in (("a", "b"), ("b", "c"), ("c", "a")):
            self.assertEqual(ledger.initiate(transfer(a, b)).status, "settled")
        item = ledger.initiate(transfer("a", "d"))
        self.assertEqual(item.status, "verification_required")
        self.assertEqual(ledger.verify(item.id, False).status, "declined")
        self.assertEqual(len(ledger.view.payments), 3)

    def test_inclusive_thresholds(self) -> None:
        ledger = Ledger(
            scenario("empty"), MockModelProvider("suspicious"), Policy(verify=40, hold=60)
        )
        self.assertEqual(ledger.initiate(transfer("a", "b")).status, "held")
        self.assertFalse(ledger.view.payments)
