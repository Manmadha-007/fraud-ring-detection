"""Regression checks for the source pin and the installed six-fold payment model."""

from hashlib import sha256
from pathlib import Path
from unittest import TestCase, skipUnless

from analysis.phase6.source import source_matches
from ring_review.adapter import load
from ring_review.model import GraphSAGEProvider
from ring_review.payments import Ledger, Policy, RequestPayment
from ring_review.replay import REPLAY_PATH, fresh
from ring_review.scenarios.records import Snapshot

BUNDLE = Path("models/graphsage")


class FrozenDefense(TestCase):
    def test_source_pin(self) -> None:
        frozen = b"a = 1\r\nb = 2\r\n"
        pin = sha256(frozen).hexdigest()
        self.assertTrue(source_matches(frozen, pin))
        self.assertTrue(source_matches(b"a = 1\nb = 2\n", pin))
        for changed in (b"a = 1\r\nb = 2\n", b"a = 1\nb = 3\n", b"a = 1\nb = 2"):
            self.assertFalse(source_matches(changed, pin))

    @skipUnless(BUNDLE.exists() and REPLAY_PATH.exists(), "Private offline replay required")
    def test_frozen_payment_and_contact(self) -> None:
        model = GraphSAGEProvider(BUNDLE, load)
        original = Snapshot.model_validate_json(REPLAY_PATH.read_bytes())
        view, x = fresh(original)
        view, y = fresh(view)
        policy = Policy()
        contact = RequestPayment(
            request_id="contact", sender=y.payer, receiver=x.payer, amount_paise=30000
        )
        control = Ledger(view, model, policy).initiate(contact)
        self.assertEqual(control.status, "settled")
        book = Ledger(view, model, policy)
        held = book.initiate(
            RequestPayment(
                request_id="cycle", sender=x.payer, receiver=x.recipient, amount_paise=30000
            )
        )
        self.assertEqual(held.status, "held")
        if held.assessment is None:
            self.fail("Missing historical assessment")
        self.assertEqual(held.assessment.contributors, (x.recipient,))
        self.assertGreaterEqual(held.assessment.account_scores[x.recipient], policy.hold)
        follow = book.initiate(contact)
        self.assertEqual(follow.status, "verification_required")
        if follow.assessment is None or control.assessment is None:
            self.fail("Missing contact assessment")
        self.assertEqual(follow.assessment.account_scores, control.assessment.account_scores)
        self.assertEqual(follow.assessment.priority, policy.verify)
        self.assertEqual(follow.assessment.exposures[x.payer].path[0].id, held.id)
        self.assertEqual(book.view.fingerprint(), view.fingerprint())
