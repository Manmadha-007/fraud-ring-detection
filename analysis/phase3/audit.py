"""Reproduce Phase 2, then quantify matched information before fitting."""

from collections import Counter, defaultdict

import numpy as np
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score

from analysis.discovery.evaluate import match
from analysis.discovery.search import propose
from analysis.phase1.audit import TARGET, labels
from analysis.phase1.loader import checked
from analysis.phase2.inputs import collect
from analysis.phase2.metrics import predictions
from analysis.phase3.common import (
    COLUMNS,
    OUT,
    PRIVATE,
    REPORT,
    ROOT,
    SOURCE,
    TRAIN,
    VAL,
    allowed,
    graph,
    read,
    require,
    save,
    write_np,
)
from scripts.pack import checksums, digest


def pair(a, b):
    if not len(a) or not len(b):
        return np.zeros(2)
    return np.array(
        [rankdata(np.r_[a, b])[: len(a)].sum() - len(a) * (len(a) + 1) / 2, len(a) * len(b)]
    )


def run():
    manifest = read(PRIVATE / "manifest.json")
    for k, v in manifest["sha256"].items():
        require(digest(PRIVATE / k) == v, "Phase 2 artifact drift")
    require(
        manifest["source"]["hashes"]
        == [digest(p / "checksums.json") for p in [SOURCE, OUT, TARGET]],
        "Release mismatch",
    )
    require(
        all(checksums(p) == read(p / "checksums.json") for p in [OUT, TARGET]),
        "Graph inventory",
    )
    require(read(OUT / "schema.json")["columns"] == COLUMNS, "Column order")
    result = dict(manifest=digest(PRIVATE / "manifest.json"), artifacts=len(manifest["sha256"]))
    for tag, worlds in [("train", TRAIN), ("validation", VAL)]:
        data, stats = collect(tag)
        scores = predictions(data, "oof" if tag == "train" else tag)
        models = {
            k: scores[k] for k in ("extended_xgb_alt", "extended_rf_base", "extended_lr_alt")
        }
        controls = []
        settlement = []
        features = defaultdict(list)
        sums = defaultdict(lambda: np.zeros(2))
        totals = Counter()
        for i in worlds:
            key = allowed(i)
            g = graph(i)
            ids = np.array(read(checked(OUT, key))["accounts"])
            active = g["active"]
            idx = data["world"] == i
            np.testing.assert_array_equal(ids[active], data["account"][idx])
            snap = read(checked(SOURCE, "observed/" + key))
            props = propose(snap)
            strict = [p for p in props if len(p.core) >= 2]
            t = read(checked(SOURCE, "truth/" + key))
            y, _ = labels(ids, active, t["episodes"])
            ctrl, _ = labels(ids, active, t["controls"])
            ctrl = ctrl["core"] & ctrl["eligible"]
            positive = y["core"] & y["eligible"]
            np.testing.assert_array_equal(
                positive[active], data["eligible"][idx] & data["y"][idx].astype(bool)
            )
            require(not np.any(ctrl & positive), "Control collision")
            write_np(ROOT / "labels" / f"{i}.npz", **y, control=ctrl)
            controls.extend(ctrl[active])
            settlement.extend(np.isin(ids[active], t["benign_cohorts"]["settlement"]))
            acc = data["x"][idx]
            inc = np.rint(np.expm1(acc[:, 0])).astype(int)
            sent = np.rint(np.expm1(acc[:, 1]) + np.expm1(acc[:, 2])).astype(int)
            cells = defaultdict(list)
            for j, k in enumerate(zip(inc, sent, strict=True)):
                cells[k].append(j)
            a = positive[active]
            b = ctrl[active]
            for k in ("device", "beneficiary"):
                u, v = g[k + "_index"]
                unique = np.unique(np.c_[u, v], axis=0)
                shared = np.bincount(unique[:, 1])[unique[:, 1]] > 1
                features[k].extend(
                    np.isin(np.arange(len(ids)), unique[shared, 0])[active].astype(int)
                )
            features["history_repeat"].extend(
                acc[:, COLUMNS.index("week_plus_day_repeat_share")]
            )
            hit1 = match(strict, t["episodes"], False)
            hit2 = match(strict, t["controls"], False)
            totals.update(
                dict(
                    truth=len(t["episodes"]),
                    proposals=len(props),
                    structural=len(match(props, t["episodes"])),
                    strict=len(hit1),
                    controls=len(hit2),
                )
            )
            for name, values in models.items():
                s = values[idx]
                for j in cells.values():
                    sums[name + "_activity"] += pair(s[j][a[j]], s[j][b[j]])
                by = dict(zip(ids[active], s, strict=True))
                for fam in ["relay", "cycle", "distribution"]:
                    if fam == "distribution":
                        vals = [
                            [
                                by[e["collector"]]
                                for e in t[section]
                                if e["family"] == fam and e["collector"] in by
                            ]
                            for section in ("episodes", "controls")
                        ]
                    else:
                        vals = [
                            [
                                np.mean(sorted(by[u] for u in p.core)[-2:])
                                for p in h.values()
                                if p.family == fam
                            ]
                            for h in [hit1, hit2]
                        ]
                    sums[name + "_" + fam] += pair(*vals)
        p = data["eligible"] & (data["y"] == 1)
        c = np.array(controls)
        area = {}
        for k, v in {**models, **features}.items():
            v = np.array(v)
            area[k] = {
                label: roc_auc_score(p[p | q], v[p | q])
                for label, q in [
                    ("all", data["y"] == 0),
                    ("settlement", np.array(settlement)),
                    ("roles", c),
                ]
            }
        result[tag] = dict(
            stats,
            areas=area,
            matched={k: [u / n, int(n)] for k, (u, n) in sums.items()},
            roles=int(c.sum()),
            search=totals,
        )
        print(tag, area, totals, flush=True)
    v = result["validation"]
    require(
        abs(v["areas"]["extended_xgb_alt"]["roles"] - 0.5099) < 0.0001
        and v["search"]["strict"] == 172,
        "Reference drift",
    )
    save(REPORT / "audit.json", result)
    text = [
        "# Information sufficiency before training",
        "",
        "ROC area among role-comparable controls. "
        "The same active-role exclusions apply on each side.",
        "",
        "|Signal|OOF training|Validation|",
        "|---|---:|---:|",
    ]
    for name in v["areas"]:
        text.append(
            f"|{name}|{result['train']['areas'][name]['roles']:.4f}|{v['areas'][name]['roles']:.4f}|"
        )
    text.extend(
        [
            "",
            "The refined generator draws group shape and timing from common mechanisms. "
            "Device sharing differs slightly by flag. "
            "The near-chance role comparison is evidence of "
            "weak separation by these signals alone. It does not establish that "
            "every graph statistic is uninformative. "
            "Preserve the reservation and test complete candidates separately.",
            "",
            "[Pooled, activity-conditioned and family diagnostics](audit.json)",
        ]
    )
    (REPORT / "audit.md").write_text("\n".join(text) + "\n", encoding="utf8")


if __name__ == "__main__":
    run()
