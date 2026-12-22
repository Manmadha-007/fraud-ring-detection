"""Offline regression checks for authorized train and validation artifacts."""

import unittest
from unittest.mock import patch

import numpy as np

from analysis.discovery.evaluate import match
from analysis.phase1.graphs import construct
from analysis.phase3 import sage
from analysis.phase3.candidates import restore
from analysis.phase3.common import (
    COLUMNS,
    REPORT,
    ROOT,
    SOURCE,
    TRAIN,
    VAL,
    allowed,
    digest,
    graph,
    population,
    read,
    split,
)
from analysis.phase3.heads import pair_deltas, proposal_rows
from analysis.phase3.prepare import supervise
from analysis.phase3.replay import bundles, motif, predict, rank


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.g = dict(
            x=np.zeros((4, 26)),
            edge_index=np.array([[0, 0, 2, 1], [1, 1, 1, 2]]),
            edge_age=np.array([0, 0, 1440, 100]),
            edge_paise=np.ones(4),
        )
        self.x = np.array([2.0, 5.0, 8.0, 4.0])

    def test_direction(self):
        a, b = sage.adjacency(self.g, "directed")
        np.testing.assert_allclose(a @ self.x, [0, 4, 5, 0])
        np.testing.assert_allclose(b @ self.x, [5, 8, 5, 0])
        self.assertAlmostEqual((sage.adjacency(self.g, "unique")[0] @ self.x)[1], 5)
        self.assertAlmostEqual((sage.adjacency(self.g, "recent")[0] @ self.x)[1], 3.2, places=5)

    def test_relations(self):
        for rel in ("device", "beneficiary"):
            self.g[rel + "_index"] = np.empty((2, 0), int)
            self.g[rel + "_quality"] = np.empty(0)
        self.assertEqual(sage.adjacency(self.g, "relations")[-1].nnz, 0)
        self.g["device_index"] = np.array([[0, 1, 2], [0, 0, 0]])
        self.g["device_quality"] = np.ones(3)
        np.testing.assert_allclose(
            sage.adjacency(self.g, "relations")[2] @ self.x, [6.5, 5, 3.5, 0]
        )

    def test_invalid(self):
        for age in (-1, 11520):
            self.g["edge_age"][0] = age
            with self.assertRaises(ValueError):
                sage.design(self.g, "directed")
        self.g["x"][0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "Feature"):
            sage.design(self.g, "standard")

    def test_gradient(self):
        rng = np.random.default_rng(160)
        ops = sage.adjacency(self.g, "directed")
        x = sage.concat(rng.normal(size=(4, 17)), ops)
        params = [p.astype(float) for p in sage.initialize(3, rng, True)]
        args = (x, ops, np.array([1, 0, 1, 0]), np.array([0.5, 0.5, 0.2, 0]))
        _, grads = sage.gradient(params, *args)
        for p, g in zip(params, grads, strict=True):
            j = np.abs(g).argmax()
            p.flat[j] += 1e-6
            hi = sage.gradient(params, *args)[0]
            p.flat[j] -= 2e-6
            lo = sage.gradient(params, *args)[0]
            p.flat[j] += 1e-6
            self.assertAlmostEqual((hi - lo) / 2e-6, g.flat[j], places=6)


class Artifacts(unittest.TestCase):
    def test_masks_and_folds(self):
        for i in [0, 49, 60, 61, 66]:
            with self.assertRaises(ValueError):
                allowed(i)
        seen = []
        for j in range(6):
            a, b, c = split(j)
            seen.extend(c)
            self.assertEqual(sorted(a + b + c), list(TRAIN))
            for mode in sage.MODES:
                record = read(ROOT / "models" / mode / "manifest.json")[j]
                self.assertEqual(
                    [record[k] for k in ("fit", "stop", "held")], list(map(list, (a, b, c)))
                )
                self.assertEqual(
                    {
                        int(p.stem.split("-")[1])
                        for p in (ROOT / "scores" / mode).glob(f"{j}-*.npz")
                    },
                    set(c + VAL),
                )
        self.assertEqual(seen, list(TRAIN))
        for i in TRAIN + VAL:
            t = population(i)
            self.assertFalse(
                np.any(t["eligible"] & (t["passive"] | t["unsupported_collector"]))
            )

    def test_artifact_integrity(self):
        for k, v in read(ROOT / "manifest.json")["files"].items():
            self.assertEqual(digest(ROOT / k), v, k)
        with self.assertRaises(ValueError):
            sage.load(ROOT / "models/directed/fold-0.npz", "wrong")

    def test_cpu(self):
        b = bundles("directed")[0]
        g = graph(1)
        p, z = sage.infer(b, g, COLUMNS)
        with np.load(ROOT / "scores/directed/0-1.npz") as ref:
            np.testing.assert_allclose(p, ref["p"], atol=1e-6)
            np.testing.assert_allclose(z, ref["z"], atol=1e-5)
        with self.assertRaises(ValueError):
            sage.infer(b, g, COLUMNS[::-1])
        b[-1][-1][0] += 2
        self.assertGreater(np.max(abs(p - sage.infer(b, g, COLUMNS)[0])), 0.1)

    def test_no_truth(self):
        snap = read(SOURCE / "observed" / allowed(37))
        b = bundles("directed")
        p, q = predict(snap, b)
        with patch("analysis.phase3.replay.read", side_effect=AssertionError("file access")):
            new, order = predict(dict(snap, truth={"episodes": []}), b)
        np.testing.assert_array_equal(new, p)
        self.assertEqual(q, order)
        g, _ = construct(snap)
        tree, _ = motif(snap)
        with np.load(ROOT / "account.npz") as ref:
            np.testing.assert_allclose(tree[g["active"]], ref["p"][ref["validation"] == 37])

    def test_duplicates(self):
        for i in TRAIN + VAL:
            t = read(SOURCE / "truth" / allowed(i))
            rows = read(ROOT / "observed" / f"{i}.json")["records"]
            actual = supervise(rows, t)
            labels = read(ROOT / "labels" / f"{i}.json")
            self.assertEqual(actual, [labels[r["key"]] for r in rows])
            if i == 1:
                r = rows[actual.index("positive")]
                self.assertEqual(supervise([r, r], t), ["positive", "ambiguous"])
                self.assertEqual(len(match([restore(r)] * 2, t["episodes"])), 1)
                self.assertEqual(supervise([dict(r, start=0, end=1)], t), ["ambiguous"])

    def test_rank(self):
        r = proposal_rows(1)[0]
        ids = r["core"]
        q = rank([r], ids, np.arange(len(ids)) * 0.001)
        self.assertAlmostEqual(q[0]["score"], (len(ids) - 1.5) * 0.001)
        x, y = pair_deltas(
            np.arange(4)[:, None],
            np.array([1, 0, 1, 0]),
            np.array([1, 1, 2, 2]),
            np.array([1, 1, 2, 3]),
        )
        np.testing.assert_array_equal(x[:, 0], [-1, 1])
        np.testing.assert_array_equal(y, [1, 0])

    def test_candidate_replay(self):
        from analysis.phase3.replay import candidate_scores

        scores = candidate_scores(read(SOURCE / "observed" / allowed(37)))
        with np.load(ROOT / "group_scores.npz") as ref:
            values = dict(zip(ref["keys"], ref["candidate_xgb"], strict=True))
            np.testing.assert_allclose(
                [r["score"] for r in scores], [values[r["key"]] for r in scores]
            )
        self.assertEqual(len(scores), len(proposal_rows(37)))
        with self.assertRaises(FileNotFoundError):
            sage.load(ROOT / "models/directed/missing-fold.npz", "none")

    def test_reference(self):
        q = read(REPORT / "queues.json")["results"]
        self.assertEqual(q["all/order/10"]["hits"], 37)
        self.assertEqual(q["all/order/25"]["hits"], 81)
        self.assertEqual(q["all/extended_xgb_alt/25"]["innocent"], 1088)
        self.assertEqual(q["strict"]["hits"], 172)
        for key, v in q.items():
            if key.startswith("all/"):
                self.assertLessEqual(v["hits"], 172)
                self.assertEqual(v["hits"], v["relay"] + v["cycle"])
                self.assertEqual(v["miss"] + v["hits"], 229)
