"""Post-run integrity and hand-calculated evaluation checks."""

import unittest

import numpy as np

from analysis.phase5.freeze import OUT, D, P, digest, read, save
from analysis.phase5.inference import key
from analysis.phase5.outcomes import counts, top


class Audit(unittest.TestCase):
    def test_hand(self):
        m = top(np.array([0.7, 0.7, 0.2, 0.5]), np.array([1, 1, 2, 2]), 1)
        self.assertEqual(m.tolist(), [True, False, False, True])
        r = counts(np.array([True, True, False, False]), m)
        self.assertEqual([r[k] for k in ("tp", "fp", "fn", "tn")], [1] * 4)
        self.assertEqual(r["f1"], 0.5)

    def test_scope(self):
        for n in [36, 67]:
            with self.assertRaises(ValueError):
                key(n)
        self.assertEqual(key(49), "test/world-049.json")
        self.assertEqual(key(61), "shift/world-061.json")

    def test_locks(self):
        self.assertTrue((D / "unsealed.json").exists())
        self.assertEqual(read(D / "unsealed.json")["verified"], digest(D / "verified.json"))
        self.assertEqual(read(D / "verified.json")["files"], read(D / "sealed.json")["files"])
        for name, h in read(D / "sealed.json")["files"].items():
            self.assertEqual(digest(D / name), h)

    def test_outputs(self):
        for name, n in [("validation", 12), ("test", 12), ("shift", 6)]:
            d = read(OUT / (name + ".json"))
            self.assertEqual(len(d["worlds"]), n)
            for _k, r in d["groups"].items():
                if "25" not in r:
                    continue
                v = r["25"]
                self.assertLessEqual(v["alerts"], 25 * n)
                self.assertEqual(
                    v["hits"], sum(v[j] for j in ["relay", "cycle", "distribution"])
                )
                self.assertLessEqual(v["hits"], v["alerts"])
            for a in d["accounts"].values():
                for r in a.get("policies", {}).values():
                    self.assertEqual(r["tp"] + r["fn"], d["negative"]["fn"])
                    self.assertEqual(r["fp"] + r["tn"], d["negative"]["tn"])


def audit():
    records = {
        k: read(D / (k + ".json"))
        for k in ["validation", "freeze", "sealed", "verified", "unsealed", "joined"]
    }
    m = read(P / "manifest.json")
    save(
        OUT / "audit.json",
        dict(
            versions=m["versions"],
            python=records["freeze"]["python"],
            hashes={k: digest(D / (k + ".json")) for k in records},
            chronology={
                k: r.get("time", r.get("end")) for k, r in records.items() if k != "joined"
            },
            files=records["freeze"]["files"],
            evaluator=records["unsealed"]["script"],
            runs={
                k: {
                    j: v
                    for j, v in records[k].items()
                    if j in ["cold", "times", "peak", "files"]
                }
                for k in ["validation", "sealed", "verified"]
            },
            outputs={k: digest(OUT / (k + ".json")) for k in ["test", "shift", "validation"]},
        ),
    )


if __name__ == "__main__":
    audit()
