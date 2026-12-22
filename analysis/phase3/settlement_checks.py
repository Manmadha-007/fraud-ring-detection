"""Regression checks on training and validation only."""

import unittest

import numpy as np

from analysis.phase3.common import (
    COLUMNS,
    ROOT,
    SOURCE,
    VAL,
    allowed,
    digest,
    graph,
    read,
    split,
)
from analysis.phase3.sage import infer, load
from analysis.phase3.settlement_eval import prefix, select
from analysis.phase3.settlement_graph import OUT, PRIVATE
from analysis.phase3.settlement_queues import select as choose_groups
from analysis.phase3.settlement_replay import predict
from analysis.phase3.settlement_stress import threshold


class FollowUp(unittest.TestCase):
    def test_ties(self):
        p = np.array([0.8, 0.7, 0.7, 0.1], dtype="f")
        y = np.array([False, False, True, True])
        cutoff = threshold(p, np.ones(4, bool), 0.5)
        self.assertEqual(int((p.astype(float) >= cutoff).sum()), 1)
        m, _ = prefix(p, y, 1)
        self.assertEqual(m.tolist(), [True, True, True, False])
        with self.assertRaises(ValueError):
            prefix(p, y, 3)

    def test_inventory(self):
        inventory = read(PRIVATE / "manifest.json")
        self.assertEqual(digest(ROOT / "manifest.json"), inventory["baseline"])
        for k, v in inventory["files"].items():
            self.assertEqual(digest(PRIVATE / k), v)

    def test_folds(self):
        folder = PRIVATE / "models/recent"
        for j, r in enumerate(read(folder / "manifest.json")):
            self.assertEqual([r[k] for k in ("fit", "stop", "held")], list(map(list, split(j))))
            i = r["held"][0]
            bundle = load(folder / f"fold-{j}.npz", r["sha"])
            p, _ = infer(bundle, graph(i), COLUMNS)
            with np.load(PRIVATE / "scores/recent" / f"{j}-{i}.npz") as z:
                np.testing.assert_allclose(p, z["p"], atol=1e-6)
        for task in ["account", "group"]:
            with (
                np.load(PRIVATE / f"{task}-oof.npz") as a,
                np.load(PRIVATE / f"{task}-validation.npz") as b,
            ):
                self.assertFalse(np.intersect1d(a["keys"], b["keys"]).size)
                self.assertEqual(set(np.unique(b["world"])), set(VAL))
                self.assertEqual(set(np.unique(a["world"])), set(range(1, 37)))

    def test_policy(self):
        a = read(OUT / "accounts.json")
        g = read(OUT / "groups.json")
        self.assertEqual(select(a["train"]), a["selected"])
        self.assertEqual(choose_groups(g["train"]), g["selected"])
        self.assertEqual(g["validation"]["queue"]["group_reference/25"]["innocent"], 1037)
        for model in [*a["validation"].values(), read(OUT / "audit.json")["validation"]]:
            self.assertEqual(model["budget"]["flags"], 1802)
            for n in ["429", "849"]:
                self.assertEqual(model[n]["tp"], int(n))
                self.assertEqual(model[n]["settlement"] + model[n]["other"], model[n]["fp"])

    def test_observed_replay(self):
        snap = read(SOURCE / "observed" / allowed(37))
        active = graph(37)["active"]
        for k in ["limited", "no_device"]:
            p, flags, rank = predict(snap, k)
            self.assertFalse(flags[~active].any())
            self.assertTrue(len(rank) > 0)
            with np.load(
                PRIVATE / ("stress.npz" if k == "no_device" else "account-ranking.npz")
            ) as z:
                np.testing.assert_allclose(p[active], z[k][: active.sum()])
            updated = dict(snap, truth={"episodes": []})
            if k == "no_device":
                updated["associations"] = []
            new, alerts, rows = predict(updated, k)
            np.testing.assert_array_equal(new, p)
            np.testing.assert_array_equal(alerts, flags)
            self.assertEqual(rows, rank)
        with self.assertRaises(ValueError):
            predict(snap, "invalid")
