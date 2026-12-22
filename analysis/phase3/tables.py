"""Expand aggregate tables into the reviewed narrative."""

from pathlib import Path
from statistics import median

from analysis.phase3.common import REPORT, read
from analysis.phase3.sage import MODES


def table(header, rows):
    def line(row):
        return (
            "| "
            + " | ".join(f"{x:.4f}" if isinstance(x, float) else str(x) for x in row)
            + " |"
        )

    return "\n".join(
        [
            line(header.split("|")),
            line(["---"] + ["---:"] * header.count("|")),
            *map(line, rows),
        ]
    )


def run():
    def data(key):
        return read(REPORT / (key + ".json"))

    a = data("accounts")
    names = [
        "extended_lr_alt",
        "extended_rf_base",
        "local_xgb_alt",
        "extended_xgb_alt",
        *MODES,
        "motif",
    ]
    q = data("queues")["results"]
    h = data("heads")["metrics"]
    h["tuned"] = data("search")["candidate"]

    def metrics(keys):
        return [[k, *[a[k][s] for s in keys.split()]] for k in names]

    tables = {}
    tables["accounts"] = table(
        "Account model|OOF AP|AP|ROC|Role AUC|Precision|Recall|F1|F2|MCC|Balanced accuracy",
        metrics("oof ap roc roles precision recall f1 f2 mcc balanced"),
    )
    tables["counts"] = table(
        "Model|Threshold|TN|FP|FN|TP|Accuracy|All flags|All-active AP"
        "|Raw Brier|Calibrated Brier",
        [
            [
                *row,
                a[row[0]]["full"]["ap"],
                a[row[0]]["raw"]["brier"],
                a[row[0]]["cal"]["brier"],
            ]
            for row in metrics("threshold tn fp fn tp acc flagged")
        ],
    )
    tables["family"] = table(
        "Model|Relay / 707|Cycle / 209|Hub / 45|Settlement / 2,777"
        "|Cycles at 1,802 flags|Benign at 1,802",
        [
            [
                k,
                *[
                    a[k]["groups"][f][0]
                    for f in ["relay", "cycle", "distribution", "settlement"]
                ],
                a[k]["matched_cycle"],
                a[k]["matched_fp"],
            ]
            for k in names
        ],
    )
    tables["heads"] = table(
        "Candidate method|AP|ROC|Matched control ROC",
        [[k, v["ap"], v["auc"], v["controls"]] for k, v in h.items()],
    )
    rows = []
    for key, v in q.items():
        if key.startswith("all/") and key.endswith("/25"):
            x = q[key[:-2] + "10"]
            rows.append(
                [
                    key.split("/")[1],
                    x["hits"],
                    x["precision"],
                    x["recall"],
                    x["innocent"],
                    *[
                        v[j]
                        for j in [
                            "hits",
                            "precision",
                            "recall",
                            "f1",
                            "innocent",
                            "hub",
                            "duplicates",
                            "miss",
                            "relay",
                            "cycle",
                        ]
                    ],
                ]
            )
    tables["ranking"] = table(
        "Method|Hits 10|P10|R10|Benign 10|Hits 25|P25|R25|F1 25"
        "|Benign 25|Hubs|Duplicates|Miss|Relay|Cycle",
        rows,
    )
    rows = []
    for mode in MODES:
        r = data(mode)
        rows.append(
            [
                mode,
                ", ".join(str(x["epoch"]) for x in r),
                round(sum(x["seconds"] for x in r), 2),
                round(median(x["cold"] for x in r) * 1000, 2),
                round(median(x["latency"] for x in r) * 1000, 2),
                round(max(x["peak"] for x in r) / 2**20, 1),
                sum(x["size"] for x in r),
            ]
        )
    tables["resources"] = table(
        "Encoder|Best epochs|Fit s|Load ms|Forward ms|Peak MiB|Six files B", rows
    )
    text = Path(__file__).with_name("narrative.md").read_text(encoding="utf8")
    for k, v in tables.items():
        text = text.replace("{{" + k + "}}", v)
    (REPORT / "README.md").write_text(text, encoding="utf8", newline="\n")


if __name__ == "__main__":
    run()
