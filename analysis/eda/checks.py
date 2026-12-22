"""Hand checks for the descriptive metrics and reconciliation of this data release."""

import json
import unittest
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "reports" / "eda"


def read(name):
    return json.loads((OUT / f"{name}.json").read_bytes())


class AnalysisChecks(unittest.TestCase):
    def test_directed_multigraph(self):
        from common import graph

        # A -> B twice, B -> A and B -> C. D has only a self-link.
        g = graph(4, [0, 0, 1, 1, 3], [1, 1, 0, 2, 3])
        self.assertEqual((g["loops"], g["isolates"], g["repeat_nonloop"]), (1, 1, 1))
        self.assertEqual((g["unique_pairs"], g["reciprocated_pairs"]), (3, 2))
        self.assertEqual((g["largest_weak"], g["largest_strong"]), (3, 2))
        self.assertEqual(g["degree"]["max"], 3)
        self.assertEqual(g["top1pct_incidence"], 4 / 8)

    def test_strict_paths(self):
        from relay import paths

        def event(key, start, end, time):
            return dict(
                id=key,
                sender=start,
                receiver=end,
                time=time,
                kind="transfer" if end else "exit",
            )

        events = [
            event("ab", "A", "B", 1),
            event("bc", "B", "C", 2),
            event("cx", "C", "X", 3),
            event("xb", "X", "B", 1),  # would revisit X
            event("cc", "C", "C", 2),  # self-link
            event("de", "D", "E", 3),
            event("ex", "E", "X", 3),  # tie
            event("end", "X", None, 5),
        ]
        self.assertEqual(paths(events), {})  # only one eligible final relay
        events.append(event("ex2", "E", "X", 4))
        expected = {("C", ("bc", "cx")), ("C", ("ab", "bc", "cx")), ("E", ("de", "ex2"))}
        self.assertCountEqual(paths(events[::-1])["end"], expected)


class AggregateChecks(unittest.TestCase):
    def test_holdouts_and_training_totals(self):
        worlds = read("worlds")
        training = read("training")
        self.assertEqual(
            Counter(w["split"] for w in worlds),
            {"train": 18, "teaching": 2, "validation": 6, "test": 6},
        )
        self.assertEqual(
            set(training["by_world"]),
            {w["world"] for w in worlds if w["split"] in {"train", "teaching"}},
        )
        train = [w for w in worlds if w["split"] == "train"]
        groups = training["signals"]
        active = sum(w["day"]["active"] for w in train)
        self.assertEqual(active, 14747)
        self.assertEqual(
            sum(groups[g]["count"] for g in ("core", "settlement", "other_excl_settlement")),
            active,
        )
        for key, value in training["totals"].items():
            self.assertEqual(sum(training["by_world"][w["world"]][key] for w in train), value)

    def test_scan_inventory(self):
        external = [read("HI-Small"), read("LI-Small")]
        for dataset in external:
            self.assertEqual(sum(dataset["daily_counts"]), dataset["rows"])
            self.assertEqual(sum(dataset["daily_positive"]), dataset["positives"])
        total = sum(d["rows"] for d in external)
        total += sum(d["graph"]["edges"] for d in read("amlsim")["graphs"].values())
        total += sum(w["payments"] for w in read("worlds") if w["split"] != "teaching")
        self.assertEqual(total, 12_522_521)


if __name__ == "__main__":
    unittest.main()
