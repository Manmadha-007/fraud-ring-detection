"""Phase 4 regression checks on the offline development artifacts."""

import unittest

import joblib
import numpy as np

from analysis.phase3.common import FOLDS, ROOT, TRAIN, VAL, digest, read, split
from analysis.phase4.base import CT, P, R
from analysis.phase4.evaluate import inner
from analysis.phase4.hybrid import apply, arrays, design, fit, pool, score


class Checks(unittest.TestCase):
    def test_lineage(self):
        for j, held in enumerate(FOLDS):
            self.assertFalse(set(held) & set(VAL))
            for folder in (ROOT, CT):
                r = read(folder / "models/recent/manifest.json")[j]
                self.assertEqual(
                    [r[k] for k in ("fit", "stop", "held")], list(map(list, split(j)))
                )
            for i in held:
                fit_set = set(held) - {i}
                self.assertFalse(fit_set & (set(TRAIN) - set(held)))
                self.assertNotIn(i, fit_set)
        for task in ("account", "group"):
            data, s = inner(task)
            self.assertEqual(set(data["w"]), set(TRAIN))
            for p in s.values():
                self.assertTrue(len(p) == len(data["ids"]) and np.isfinite(p).all())

    def test_inner(self):
        d = design(0, "train")[1]
        mask = d["w"] == 1
        b = fit(d, d["a"] & ~mask)
        result = score(d, b)
        for k, v in arrays(P / "inner-group0.npz").items():
            np.testing.assert_allclose(result[k][mask], v[mask])

    def test_reload_truth_weights(self):
        d = design(0, "val")[0]
        b = joblib.load(P / "account0.joblib")
        ref = apply(d, b)
        clean = {k: d[k] for k in ("x", "extra", "w")}
        other = apply(clean, joblib.load(P / "account0.joblib"))
        for k, p in ref.items():
            np.testing.assert_array_equal(p, other[k])
        b[0]["logistic"].coef_[:] = 0
        self.assertGreater(np.max(np.abs(ref["logistic"] - apply(clean, b)["logistic"])), 0.01)
        clean["x"][0, 0] = np.nan
        with self.assertRaises(ValueError):
            apply(clean, b)

    def test_integrity(self):
        f = read(P / "manifest.json")
        for k, v in f["files"].items():
            self.assertEqual(digest(P / k), v)
        self.assertEqual(len(read(P / "columns.json")["candidate"]), 45)

    def test_precision(self):
        v = pool(
            np.array([[0.101], [0.1002], [0.1003]]),
            ["a", "b", "c"],
            [dict(core=["b", "c", "a"])],
        )
        self.assertAlmostEqual(v.item(), 0.10065)
        with self.assertRaises(KeyError):
            pool(np.ones((2, 1)), ["a", "b"], [dict(core=["a", "c"])])

    def test_limits(self):
        for key, v in read(R / "queues.json")["all"].items():
            self.assertEqual(v["hits"] + v["miss"], 229)
            self.assertLessEqual(v["alerts"], 12 * int(key.split("/")[-1]))
            self.assertEqual(v["hits"], v["relay"] + v["cycle"])
        for v in read(R / "accounts.json").values():
            if "budget" in v:
                self.assertEqual(v["budget"]["flags"], 1802)
                self.assertEqual(v["429"]["tp"], 429)
