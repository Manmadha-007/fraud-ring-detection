import unittest
from datetime import UTC, datetime, timedelta

from ring_review.demo import scenario
from ring_review.graph import investigate
from ring_review.scenarios.records import Account, Payment, Snapshot


class GraphTests(unittest.TestCase):
    def test_convergence(self) -> None:
        view = scenario("empty")
        payments = tuple(
            Payment(
                id=str(i),
                kind="transfer",
                sender=a,
                receiver=b,
                amount_paise=1,
                occurred_at=view.cutoff - timedelta(minutes=5 - i),
                available_at=view.cutoff,
            )
            for i, (a, b) in enumerate(
                [("a", "c"), ("b", "d"), ("c", "e"), ("d", "e"), ("e", "f")]
            )
        )
        evidence = investigate(
            Snapshot(
                accounts=view.accounts, payments=payments, associations=(), cutoff=view.cutoff
            ),
            {"c"},
        )
        self.assertEqual(evidence.candidates, [("c", "d", "e")])
        self.assertFalse(evidence.truncated)
        self.assertFalse(evidence.cycles)

    def test_order_parallel_and_cycle(self) -> None:
        now = datetime.now(UTC)

        def payment(i: int, a: str, b: str, minutes: int) -> Payment:
            return Payment(
                id=str(i),
                sender=a,
                receiver=b,
                amount_paise=1,
                kind="transfer",
                occurred_at=now - timedelta(minutes=minutes),
                available_at=now,
            )

        view = Snapshot(
            cutoff=now,
            accounts=tuple(Account(id=a, opened_at=now - timedelta(days=2)) for a in "abc"),
            associations=(),
            payments=(
                payment(1, "a", "b", 3),
                payment(2, "a", "b", 2),
                payment(3, "b", "c", 2),
                payment(4, "c", "a", 1),
                payment(5, "a", "b", 1440),
            ),
        )
        evidence = investigate(view, {"a"})
        self.assertEqual([[p.id for p in path] for path in evidence.cycles], [["1", "3", "4"]])
        self.assertFalse(evidence.candidates)
        self.assertEqual({p.id for path in evidence.paths for p in path}, {"1", "2", "3", "4"})
