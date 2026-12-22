"""Timing, feature isolation, replay and promotion guardrails."""

import gzip
import json
import unittest

import numpy as np

from analysis.phase3.common import SOURCE, TRAIN, VAL, allowed, digest, read
from analysis.phase3.context_eval import choose
from analysis.phase3.context_features import DAY, END, OUT, PRIVATE, ledger, profile
from analysis.phase3.context_replay import predict


class HistoryChecks(unittest.TestCase):
    def test_window_integrity(self):
        snap = dict(
            cutoff="2026-01-31T00:00:00+00:00",
            accounts=[dict(id=k, opened_at="2026-01-01T00:00:00+00:00") for k in ["a", "b"]],
            payments=[],
        )
        e = [22 * DAY, "event", "a", "b", 150, END, "bank", "INR"]
        x, _ = ledger(snap, [e])
        self.assertEqual(x[3, 0], 8)
        for bad in [
            [e, e],
            [[*e[:5], END + 1, *e[6:]]],
            [[*e[:5], 1, *e[6:]]],
            [[22 * DAY + 1, *e[1:]]],
        ]:
            with self.assertRaises(ValueError):
                ledger(snap, bad)

    def test_horizon(self):
        events = np.array(
            [
                [0, 1, 400, 0, 0, 0, 0],
                [0, 1, 400, 7, 0, 0, 0],
                [0, 1, 400, 8, 1, 0, 0],
                [0, 1, 400, 29, 0, 0, 0],
            ]
        ).T
        rows = [dict(nodes=[0, 1], hub="b", evidence=[(0, "id", "a", "b", 400)])]
        for days, expected in [(7, 1), (29, 3)]:
            x, cols, y, names = profile(events, {"a": 0, "b": 1}, rows, days)
            self.assertEqual(y[0, names.index("hist_repeat")], expected)
            self.assertEqual(x[0, cols.index("hist_active")], expected / days)
            self.assertEqual(x[1, cols.index("biz_card_receipts")], 0 if days == 7 else 1 / 3)

    def test_observed(self):
        key = allowed(37)
        snap = read(SOURCE / "observed" / key)
        with gzip.open(SOURCE / "history" / (key + ".gz")) as f:
            history = json.load(f)
        out = predict(dict(snap, truth={"episodes": []}), history)
        for task, col in [("account", "ids"), ("group", "keys")]:
            with np.load(PRIVATE / f"{task}-validation.npz") as z:
                mask = z["world"] == 37
                np.testing.assert_array_equal(out[col], z["keys"][mask])
                np.testing.assert_allclose(out[task], z["combined"][mask], atol=1e-6)
        with np.load(PRIVATE / "scores.npz") as z:
            np.testing.assert_allclose(
                out["profile_graph"], z["profile_graph"][: len(out["ids"])], atol=1e-6
            )

    def test_files(self):
        for k, v in read(PRIVATE / "manifest.json")["files"].items():
            self.assertEqual(digest(PRIVATE / k), v)
        for task in ("account", "group"):
            with (
                np.load(PRIVATE / f"{task}-oof.npz") as a,
                np.load(PRIVATE / f"{task}-validation.npz") as b,
            ):
                self.assertEqual(set(a["world"]), set(TRAIN))
                self.assertEqual(set(b["world"]), set(VAL))
                self.assertEqual(len(np.intersect1d(a["keys"], b["keys"])), 0)

    def test_selection(self):
        a = read(OUT / "accounts.json")
        g = read(OUT / "groups.json")
        self.assertEqual(a["selected"], choose(a["train"], g["train"]["queue"]))
        for v in a["validation"].values():
            self.assertEqual(v["budget"]["flags"], 1802)
            self.assertEqual(v["yield_curve"]["45"]["tp"], 433)
        for method in ("short", "combined", "history", "continuity", "business"):
            for prefix in ("acct_", "new_"):
                self.assertIn(prefix + method + "/25", g["validation"]["queue"])
        self.assertEqual(g["validation"]["queue"]["group_context/25"]["hits"], 89)
