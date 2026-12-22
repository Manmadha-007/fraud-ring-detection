"""Deterministic small examples for the offline policy."""

import unittest

from analysis.discovery.evaluate import match
from analysis.discovery.search import Edge, consolidate, discover, maximal, observed
from analysis.relay_v3.generate import simulate, validate


def candidates(*rows):
    return maximal(consolidate(discover(rows)[0]))


class Checks(unittest.TestCase):
    def test_relay(self):
        legs = [
            Edge(100, "1", "p", "a", 100),
            Edge(200, "2", "a", "b", 90),
            Edge(300, "3", "b", "c", 80),
            Edge(400, "4", "c", "h", 70),
            Edge(110, "5", "q", "d", 100),
            Edge(210, "6", "d", "h", 90),
        ]
        rows = candidates(*legs)
        self.assertEqual(rows, candidates(*reversed(legs)))
        self.assertEqual(rows[0].core, set("abcd"))
        self.assertEqual(rows[0].context, set("pqh"))
        with_exit = candidates(*legs, Edge(410, "7", "h", None, 140))
        self.assertEqual(with_exit[0].core, set("abcdh"))
        self.assertEqual(len(with_exit[0].trace), 7)

    def test_distribution(self):
        incoming = Edge(10, "i", "p", "h", 100)
        first = Edge(20, "a", "h", "x", 25)
        second = Edge(30, "b", "h", "y", 30)
        (p,) = candidates(incoming, first, second)
        self.assertEqual(p.family, "distribution")
        self.assertEqual(p.core, {"h"})
        self.assertEqual(p.members, set("hxy"))
        self.assertEqual(p.context, set("pxy"))
        for e in [second._replace(t=20), second._replace(b="x"), second._replace(t=4)]:
            self.assertFalse(candidates(incoming, first, e))

    def test_cycle_and_matching(self):
        legs = [
            Edge(10, "x", "a", "b", 99),
            Edge(20, "y", "b", "c", 85),
            Edge(30, "z", "c", "a", 76),
        ]
        (p,) = candidates(*legs)
        self.assertEqual(p.family, "cycle")
        self.assertFalse(candidates(*legs[:-1], legs[-1]._replace(t=20)))
        truth = dict(
            family="cycle",
            episode_id="1",
            core=list("abc"),
            exit_id=None,
            start="1970-01-01T00:00:10Z",
            end="1970-01-01T00:00:30Z",
            witnesses=["x", "y", "z"],
        )
        self.assertEqual(len(match([p, p], [truth])), 1)
        self.assertEqual(len(match([p], [truth, truth | {"episode_id": "2"}])), 1)
        for bad in [
            dict(witnesses=["missing"]),
            dict(family="relay"),
            dict(core=["a", "e", "d"]),
            dict(start="1970-01-01T00:01:00Z", end="1970-01-01T00:01:10Z"),
        ]:
            self.assertFalse(match([p], [truth | bad]))

    def test_visibility(self):
        cut = "2026-01-02T00:00:00Z"
        visible = dict(
            id="i",
            sender="s",
            receiver="r",
            occurred_at=cut,
            available_at=cut,
            status="settled",
            amount_paise=100,
        )
        rows = [
            visible,
            visible | dict(status="pending"),
            visible | dict(available_at="2026-01-03T00:00:00Z"),
            visible | dict(occurred_at="2026-01-01T00:00:00Z"),
        ]
        self.assertEqual(len(list(observed(dict(cutoff=cut, payments=rows)))), 1)

    def test_cap_and_invalid_edges(self):
        edges = [Edge(1, str(i), str(i), "hub", 100) for i in range(105)]
        self.assertEqual(discover(edges)[1]["inbound"], 9)
        self.assertFalse(discover(edges, False)[1])
        with self.assertRaises(ValueError):
            discover(edges * 2)

    def test_revision_replay(self):
        meta = dict(
            split="train",
            seed=842,
            cutoff="2026-01-01T18:30:00+00:00",
            band="dense",
            refined=True,
        )
        world = simulate(600, meta)
        validate(*world)
        self.assertEqual(world, simulate(600, meta))


if __name__ == "__main__":
    unittest.main()
