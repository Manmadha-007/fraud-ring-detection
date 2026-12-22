import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np

from analysis.phase2.inputs import PRIVATE, REPORT, allowed, collect, read
from analysis.phase2.metrics import calibrated, counts, operating, predictions, skill
from analysis.phase2.train import fit, folds, miner, scores, weights


class BaselineChecks(unittest.TestCase):
    def setUp(self):
        self.w = np.repeat(np.arange(1, 37), 20)
        self.y = np.tile([0, 0, 0, 1], 180)
        self.x = np.random.default_rng(61).normal(size=(720, 3)) + self.w[:, None]

    def test_no_reserved(self):
        for i in (0, 49, 60, 61, 66):
            with self.assertRaises(ValueError):
                allowed(i)
        with self.assertRaises(ValueError):
            collect("test")
        with self.assertRaises(ValueError):
            list(folds(self.w + 1, 6))

    def test_nested(self):
        coverage = np.zeros(len(self.y))
        for a, b in folds(self.w, 6):
            self.assertFalse(set(self.w[a]) & set(self.w[b]))
            coverage += b
            for train, test in folds(self.w[a], 3):
                self.assertFalse(set(self.w[a][train]) & set(self.w[a][test]))
                self.assertFalse(set(self.w[a][train]) & set(self.w[b]))
        np.testing.assert_array_equal(coverage, 1)

    def test_preprocessing(self):
        a, b = next(folds(self.w, 6))
        m = fit("lr", "base", self.x[a], self.y[a], self.w[a])
        np.testing.assert_allclose(m[0].mean_, self.x[a].mean(axis=0))
        self.assertFalse(np.allclose(m[0].mean_, self.x.mean(axis=0)))
        with self.assertRaises(ValueError):
            scores(m, self.x[b, :2])
        with self.assertRaises(ValueError):
            scores(m, self.x[b] * np.nan)

    def test_mining(self):
        a, b = next(folds(self.w, 6))
        mined = miner(self.x[a], self.y[a], self.w[a])
        self.assertGreater(mined.sum(), 0)
        self.assertFalse(self.y[a][mined].any())
        self.x[b] *= -999
        np.testing.assert_array_equal(mined, miner(self.x[a], self.y[a], self.w[a]))
        np.testing.assert_equal(weights(self.y[a], "hard", mined)[mined], 3)

    def test_metrics(self):
        y = np.array([1, 0, 1, 0])
        p = np.array([0.9, 0.8, 0.6, 0.2])
        self.assertAlmostEqual(skill(y, p)["ap"], 5 / 6)
        self.assertAlmostEqual(counts(y, p > 0.7)["f1"], 0.5)
        self.assertAlmostEqual(operating(y, p)["F1"], 0.6)
        _, pred = calibrated(p, y, p)
        for probs in pred.values():
            self.assertTrue(((probs >= 0) & (probs <= 1)).all())

    def test_reload(self):
        model = fit("rf", "base", self.x, self.y, self.w)
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "model"
            joblib.dump(model, f)
            p = scores(model, self.x)
            np.testing.assert_allclose(p, scores(joblib.load(f), self.x))
            np.testing.assert_allclose(
                p, scores(fit("rf", "base", self.x, self.y, self.w), self.x)
            )

    def test_artifacts(self):
        for split, tag in [("train", "oof"), ("validation", "validation")]:
            d, _ = collect(split)
            p = predictions(d, tag)
            self.assertEqual(len(p), 29)
            self.assertTrue(all(np.all((v >= 0) & (v <= 1)) for v in p.values()))
            if split == "train":
                self.assertEqual(d["eligible"].sum(), 135317)
                self.assertEqual(d["y"][d["eligible"]].sum(), 2739)
            else:
                from analysis.phase2.inputs import COLUMNS, VIEWS

                for name, expected in p.items():
                    cols = [COLUMNS.index(k) for k in VIEWS[name.split("_")[0]]]
                    np.testing.assert_allclose(
                        scores(joblib.load(PRIVATE / (name + ".joblib")), d["x"][:, cols]),
                        expected,
                        atol=1e-7,
                    )
        r = read(REPORT / "rings.json")["validation"]
        for key, v in r.items():
            self.assertLessEqual(v["hits"], min(v["alerts"], v["truth"]), key)


if __name__ == "__main__":
    unittest.main()
