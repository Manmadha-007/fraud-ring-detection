"""Rejection tests use a disposable world, never a reserved label."""

import copy
import unittest
from datetime import timedelta

from pydantic import ValidationError

from analysis.relay_v3.compare import details
from analysis.relay_v3.generate import END, simulate, validate
from ring_review.scenarios.records import Snapshot


class V3Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = dict(split="train", seed=817, cutoff="2026-01-01T18:30:00+00:00", band="dense")
        cls.world = simulate(600, cls.m)

    def test_replay(self):
        validate(*self.world)
        self.assertEqual(self.world, simulate(600, self.m))
        self.assertNotEqual(
            self.world[0].fingerprint(), simulate(600, self.m | {"seed": 818})[0].fingerprint()
        )

    def test_funding(self):
        s, t, events, ch = self.world
        with self.assertRaisesRegex(ValueError, "Ledger|Insufficient"):
            validate(s, t | {"funding": t["funding"][1:]}, events, ch)

    def test_visibility(self):
        s, t, events, ch = self.world
        self.assertTrue(any(x[5] is None for x in events))
        self.assertTrue(any(x[5] and x[5] > END for x in events))
        with self.assertRaisesRegex(ValueError, "Ledger"):
            validate(s, t, events, ch | {"extra": ["cash", "INR", 100]})
        with self.assertRaises(ValidationError):
            Snapshot.model_validate(s.model_dump() | {"seed": 1})
        raw = s.model_dump()
        raw["payments"][0]["available_at"] = s.cutoff + timedelta(minutes=1)
        with self.assertRaises(ValidationError):
            Snapshot.model_validate(raw)

    def test_roles_and_witnesses(self):
        s, t, events, ch = self.world
        for name in ["controls", "episodes"]:
            bad = copy.deepcopy(t)
            bad[name][0]["visible"].append("fabricated")
            with self.assertRaisesRegex(ValueError, "visibility"):
                validate(s, bad, events, ch)
            bad = copy.deepcopy(t)
            bad[name][0]["core"].append("unknown")
            with self.assertRaisesRegex(ValueError, "Roles"):
                validate(s, bad, events, ch)

    def test_distinct_postings(self):
        s, t, events, ch = self.world
        with self.assertRaisesRegex(ValueError, "Posting"):
            validate(s, t, [events[0], *events], ch)

    def test_evaluation_guard(self):
        for split in ("test", "validation", "shift"):
            with self.assertRaisesRegex(ValueError, "Training only"):
                details(None, {"split": split})

    def test_motifs(self):
        families = set()
        for seed in range(10, 14):
            s, t, events, ch = simulate(600, self.m | {"seed": seed})
            validate(s, t, events, ch)
            families.update(e["family"] for e in t["episodes"] + t["controls"])
        self.assertEqual(families, {"relay", "distribution", "cycle"})


if __name__ == "__main__":
    unittest.main()
