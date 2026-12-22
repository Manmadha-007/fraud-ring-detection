import unittest
from datetime import UTC, datetime, timedelta

import numpy as np

from analysis.phase1.audit import labels
from analysis.phase1.graphs import COLUMNS, construct


def time(age):
    return (datetime(2024, 1, 31, tzinfo=UTC) - timedelta(minutes=age)).isoformat()


def sample():
    def pay(key, a, b, age):
        return dict(
            sender=a,
            receiver=b,
            amount_paise=100,
            status="settled",
            currency="INR",
            id=key,
            occurred_at=time(age),
            available_at=time(age),
            kind="transfer" if b else "exit",
        )

    return dict(
        cutoff=time(0),
        accounts=[dict(id=i, opened_at=time(15000)) for i in "abcd"],
        payments=[
            pay("1", "a", "b", 15),
            pay("2", "a", "b", 15),
            pay("3", "b", "a", 0),
            pay("4", "b", None, 0),
            pay("5", "c", "a", 1440),
        ],
        associations=[],
    )


class GraphTests(unittest.TestCase):
    def test_arithmetic(self):
        g, _ = construct(sample())
        np.testing.assert_array_equal(g["active"], [True, True, False, False])
        np.testing.assert_array_equal(g["edge_index"], [[0, 0, 1, 2], [1, 1, 0, 0]])
        np.testing.assert_array_equal(g["exit_node"], [1])
        x = dict(zip(COLUMNS, g["x"].T, strict=True))
        self.assertAlmostEqual(x["day_repeat_share"][0], 0.5)
        self.assertAlmostEqual(x["day_retained_share"][1], 0)
        self.assertAlmostEqual(x["day_reciprocal_degree"][1], np.log(2))
        self.assertAlmostEqual(x["week_plus_day_received_count"][0], np.log(3))
        self.assertEqual(x["day_fast_onward"][1], 1)

    def test_cutoff(self):
        for change in [
            dict(available_at=time(-1)),
            dict(occurred_at=time(11520)),
            dict(status="pending"),
            dict(id="2"),
            dict(currency="USD"),
        ]:
            s = sample()
            s["payments"][0].update(change)
            with self.assertRaises(ValueError):
                construct(s)

    def test_no_same_minute_flow(self):
        s = sample()
        for p in s["payments"]:
            p.update(occurred_at=time(0), available_at=time(0))
        g, _ = construct(s)
        self.assertFalse(g["x"][:, COLUMNS.index("day_fast_onward")].any())

    def test_invariance(self):
        s = sample()
        expected = construct(s)[0]["x"]
        s["payments"].reverse()
        for p in s["payments"]:
            p.update(id="r" + p["id"], available_at=time(0))
        s.update(episodes=["unused"], split="unused")
        np.testing.assert_array_equal(expected, construct(s)[0]["x"])

    def test_provider_scope(self):
        s = sample()
        s["associations"] = [
            dict(
                kind="device",
                id=p,
                reference="shared",
                account="b",
                provider=p,
                occurred_at=time(1),
                available_at=time(0),
                valid_until=time(-2),
                quality=1.0,
            )
            for p in ("one", "two")
        ]
        g, _ = construct(s)
        np.testing.assert_array_equal(g["device_index"], [[1, 1], [0, 1]])
        s["associations"][0]["valid_until"] = time(0)
        with self.assertRaises(ValueError):
            construct(s)

    def test_supervision(self):
        truth = [
            dict(family="distribution", core=list("ab"), relays=["b"]),
            dict(family="relay", core=list("cd"), exit_id=None, visible=[], collector="d"),
        ]
        result, stats = labels(list("abcde"), np.ones(5, bool), truth)
        np.testing.assert_array_equal(result["eligible"], [True, False, True, False, True])
        self.assertEqual(stats["positive"], 2)
        self.assertEqual(stats["negative"], 1)


if __name__ == "__main__":
    unittest.main()
