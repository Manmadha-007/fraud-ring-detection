import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from ring_review.demo import scenario
from ring_review.exposure import ExposurePolicy, propagate
from ring_review.graph import investigate
from ring_review.model import Export, GraphSAGEProvider, MockModelProvider
from ring_review.payments import Ledger, Policy, RequestPayment
from ring_review.scenarios.records import Payment
from ring_review.storage import Book, Workspace


def demo() -> Ledger:
    view = scenario("empty")
    history = []
    for i, (sender, receiver) in enumerate([("a", "b"), ("b", "c"), ("e", "d"), ("c", "a")]):
        at = view.cutoff - timedelta(minutes=10 - i)
        history.append(
            Payment(
                id=str(i),
                sender=sender,
                receiver=receiver,
                amount_paise=100,
                kind="transfer",
                occurred_at=at,
                available_at=at,
            )
        )
    return Ledger(
        view.model_copy(update={"payments": tuple(history)}),
        MockModelProvider(),
        Policy(verify=58),
    )


def send(book: Ledger, source: str, target: str) -> str:
    return book.initiate(
        RequestPayment(
            request_id=str(len(book.attempts)),
            sender=source,
            receiver=target,
            amount_paise=30000,
        )
    ).id


class ExposureTests(unittest.TestCase):
    def test_timed_exposure_and_restart(self) -> None:
        book = demo()
        first = send(book, "c", "d")
        before = book.attempts[first].assessment
        follow = book.attempts[send(book, "e", "d")]
        if not follow.assessment:
            self.fail("missing assessment")
        self.assertEqual(follow.status, "verification_required")
        self.assertEqual(
            follow.assessment.exposures["d"].path[0].status, "verification_required"
        )
        self.assertEqual(follow.assessment.account_scores, {"d": 10, "e": 10})
        self.assertEqual(follow.assessment.priority, 58)
        book.verify(first, True)
        state = Workspace(
            active="test", books={"test": Book(view=book.view)}, policy=book.policy
        )
        state.capture(book)
        loaded = Workspace.model_validate_json(state.model_dump_json()).open(book.model)
        self.assertEqual(loaded.attempts[first].assessment, before)
        self.assertEqual(loaded.attempts[follow.id], follow)
        after = loaded.attempts[send(loaded, "d", "f")]
        if not after.assessment:
            self.fail("missing assessment")
        self.assertEqual(after.status, "verification_required")
        self.assertEqual(after.assessment.exposures["d"].path[0].status, "settled")
        self.assertTrue("Sender" in after.assessment.reason)

    def test_receiver_model_hold_takes_precedence(self) -> None:
        book = demo()
        send(book, "d", "c")
        with TemporaryDirectory() as folder:
            bundle = Path(folder)
            (bundle / "fixture").touch()
            infer = Mock(
                return_value={a.id: 0.91 if a.id == "d" else 0.01 for a in book.view.accounts}
            )
            book.model = GraphSAGEProvider(bundle, lambda _: Export("fixture", "test", infer))
            result = book.attempts[send(book, "f", "d")]
            infer.assert_called_once_with(book.view)
            if not result.assessment:
                self.fail("missing assessment")
            self.assertEqual(result.status, "held")
            self.assertEqual(result.assessment.priority, 91)
            self.assertEqual(result.assessment.account_scores["f"], 1)
            self.assertIn("d", result.assessment.exposures)

    def test_no_forced_verification_with_floor_disabled(self) -> None:
        book = demo()
        send(book, "d", "c")
        book.exposure_policy = ExposurePolicy(verify_direct=False)
        result = book.attempts[send(book, "f", "d")]
        if not result.assessment:
            self.fail("missing assessment")
        self.assertEqual(result.status, "settled")
        self.assertGreater(result.assessment.priority, 10)
        self.assertLessEqual(result.assessment.priority, 25)

    def test_same_clock_tick_preserves_settlement_order(self) -> None:
        book = demo()
        first = send(book, "d", "c")
        second = send(book, "e", "d")
        book.verify(second, True)
        tick = datetime.now(UTC)
        for key in (first, second):
            book.attempts[key] = book.attempts[key].model_copy(update={"completed_at": tick})
        hits = propagate(
            book.view,
            investigate(book.view, set("abcdef")),
            book.attempts,
            book.exposure_policy,
            tick,
        )
        self.assertEqual([edge.id for edge in hits["e"].path], [first, second])

    def test_direction_decay_and_depth(self) -> None:
        book = demo()
        send(book, "d", "c")
        book.verify(send(book, "e", "d"), True)
        last = book.attempts[send(book, "f", "e")]
        if not last.assessment:
            self.fail("missing assessment")
        self.assertEqual(last.status, "settled")
        self.assertTrue(16 < last.assessment.priority < 18)
        evidence = investigate(book.view, set("abcdef"))
        now = datetime.now(UTC)
        for policy, expected in [
            (ExposurePolicy(direction="incoming"), set()),
            (ExposurePolicy(hops=1), {"d"}),
            (ExposurePolicy(direction="outgoing"), {"d", "e"}),
            (ExposurePolicy(hops=3), {"d", "e", "f"}),
            (ExposurePolicy(attenuation=0), {"d"}),
            (ExposurePolicy(hops=0), set()),
        ]:
            self.assertEqual(
                set(propagate(book.view, evidence, book.attempts, policy, now)), expected
            )
        self.assertTrue(
            not propagate(
                book.view,
                evidence,
                book.attempts,
                book.exposure_policy,
                now + timedelta(days=3),
            )
        )
        with self.assertRaises(ValueError):
            ExposurePolicy(hops=4)

    def test_attempt_status_does_not_create_transfers(self) -> None:
        book = demo()
        original = book.view
        book.verify(send(book, "c", "d"), False)
        self.assertEqual(book.attempts[send(book, "e", "d")].status, "settled")
        held = demo()
        held.model = MockModelProvider("critical")
        key = send(held, "d", "c")
        self.assertEqual(held.attempts[key].status, "held")
        held.model = MockModelProvider()
        prior = held.attempts[send(held, "e", "d")]
        if not prior.assessment:
            self.fail("missing assessment")
        self.assertEqual(prior.status, "verification_required")
        self.assertEqual(prior.assessment.exposures["d"].path[0].status, "held")
        self.assertEqual(held.view, original)
        held.exposure_policy = ExposurePolicy(held=0, verification_required=0)
        self.assertEqual(held.attempts[send(held, "f", "d")].status, "settled")
