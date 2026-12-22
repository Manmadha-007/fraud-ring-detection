"""Local checks with independent, disposable training fixtures."""

import copy
import unittest
from datetime import timedelta

from pydantic import ValidationError

from analysis.relay_v2.compare import candidates
from analysis.relay_v2.generate import ORIGIN, population, validate
from ring_review.scenarios.records import Snapshot


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = dict(seed=246, cutoff=ORIGIN.isoformat(), split="train")
        cls.snapshot, cls.truth = population(500, cls.meta)

    def test_replay(self):
        s, t = population(500, self.meta)
        validate(s, t)
        self.assertEqual((self.snapshot, self.truth), (s, t))
        self.assertNotEqual(
            s.fingerprint(), population(500, self.meta | {"seed": 247})[0].fingerprint()
        )
        self.assertTrue(t["missing"])
        self.assertFalse(
            {p.id for p in s.payments} & {p["id"] for p in t["missing"] + t["late"]}
        )

    def test_ledger(self):
        t = copy.deepcopy(self.truth)
        a = next(iter(t["closing"]))
        t["closing"][a] += 1
        with self.assertRaisesRegex(ValueError, "Unbalanced"):
            validate(self.snapshot, t)
        t["opening"][a] = -1
        with self.assertRaisesRegex(ValueError, "funding"):
            validate(self.snapshot, t)

    def test_revision(self):
        meta = self.meta | {"revision": 1}
        s, t = population(500, meta)
        validate(s, t)
        self.assertEqual((s, t), population(500, meta))
        self.assertNotEqual(s.fingerprint(), self.snapshot.fingerprint())
        self.assertEqual(
            sum(t["opening"].values()) - sum(t["closing"].values()),
            sum(p.amount_paise for p in s.payments if p.kind == "exit")
            + sum(p["amount_paise"] for p in t["missing"] + t["late"] if p["kind"] == "exit"),
        )

    def test_truth(self):
        t = copy.deepcopy(self.truth)
        t["episodes"][0]["visible"].append("invented")
        with self.assertRaisesRegex(ValueError, "Visibility"):
            validate(self.snapshot, t)
        t = copy.deepcopy(self.truth)
        t["episodes"][0]["collector"] = t["episodes"][0]["payers"][0]
        with self.assertRaisesRegex(ValueError, "roles"):
            validate(self.snapshot, t)

    def test_boundaries(self):
        s = self.snapshot
        for update in [
            {"seed": 3},
            {"episodes": []},
            {"truth": self.truth},
            {"split": "train"},
            {"payments": s.payments + s.payments[:1]},
        ]:
            with self.assertRaises(ValidationError):
                Snapshot.model_validate(s.model_dump() | update)
        for update in [
            {"available_at": s.cutoff + timedelta(seconds=1)},
            {"receiver": "unrelated"},
            {"amount_paise": 0},
            {"role": "payer"},
        ]:
            d = s.model_dump(mode="json")
            d["payments"][0].update(update)
            with self.assertRaises(ValidationError):
                Snapshot.model_validate(d)

    def test_path_restrictions(self):
        events = []
        for i in range(10):
            events.extend(
                [
                    dict(id=f"a{i}", sender=f"p{i}", receiver=str(i), time=1, kind="transfer"),
                    dict(id=f"b{i}", sender=str(i), receiver="c", time=2 + i, kind="transfer"),
                ]
            )
        events.append(dict(id="x", sender="c", receiver=None, time=13, kind="exit"))
        full, cap, coarse = candidates(events)
        self.assertEqual((len(full["x"]), len(cap["x"]), coarse), (10, 8, {}))
        self.assertEqual(candidates(events[:-1]), ({}, {}, {}))


if __name__ == "__main__":
    unittest.main()
