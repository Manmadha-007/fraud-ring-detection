"""Offline checks on prepared files, separate from CI. Never train or score."""

import csv
import gzip
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from ring_review.scenarios.records import Snapshot
from scripts.pack import DATA, checksums
from scripts.prepare_synthetic import DAY, Episode, Truth


def verify_files(root: Path) -> None:
    if checksums(root) != json.loads((root / "checksums.json").read_bytes()):
        raise ValueError(f"Changed dataset contents in {root.name}")


def verify_public(root: Path) -> None:
    verify_files(root)
    report = json.loads((root / "manifest.json").read_bytes())["counts"]
    for name, values in report.items():
        inputs = root / "observed" / name
        with (inputs / "accounts.csv").open(encoding="utf-8", newline="") as stream:
            rows = csv.reader(stream)
            header = next(rows)
            if header not in (["bank_join_key", "account"], ["nodeid", "init_balance"]):
                raise ValueError("Unexpected account features")
            if sum(1 for _ in rows) != values["accounts"]:
                raise ValueError("Account count mismatch")
        with (root / "truth" / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
            targets = csv.reader(stream)
            fields = next(targets)
            if fields == ["positive_event_row"]:
                positives = {int(row[0]) for row in targets}
                if (
                    len(positives) != values["labelled_positive"]
                    or min(positives) < 1
                    or max(positives) > values["transactions"]
                ):
                    raise ValueError("Invalid IBM event index")
                with gzip.open(inputs / "transfers.csv.gz", "rb") as transfers:
                    if b"Laundering" in next(transfers):
                        raise ValueError("Label in public features")
                    count = sum(1 for _ in transfers)
            elif fields == ["nodeid", "isFraud", "fraudStep"]:
                if sum(int(row[1]) for row in targets) != values["positive_accounts"]:
                    raise ValueError("Wrong AMLSim labels")
                with (inputs / "transfers.csv").open("rb") as events:
                    count = sum(1 for _ in events) - 1
            else:
                raise ValueError("Unknown targets")
        if count != values["transactions"]:
            raise ValueError(f"Incorrect row count for {name}")
        print(name, count, "verified transfers")


def verify_synthetic(root: Path) -> None:
    verify_files(root)
    seen: set[str] = set()
    previous: datetime | None = None
    totals: dict[str, Counter[str]] = {}
    worlds = json.loads((root / "manifest.json").read_bytes())["worlds"]
    if [r["split"] for r in worlds] != ["teaching"] * 2 + ["train"] * 18 + [
        "validation"
    ] * 6 + ["test"] * 6:
        raise ValueError("Unexpected split")
    for row in worlds:
        split = row["split"]
        filename = Path(split) / (row["id"] + ".json")
        view = Snapshot.model_validate_json((root / "observed" / filename).read_bytes())
        labels = json.loads((root / "truth" / filename).read_bytes())
        if not view.fingerprint() == labels["snapshot_id"] == row["snapshot_id"]:
            raise ValueError("Snapshot/label mismatch")
        truth = Truth(benign_cohorts=labels["benign_cohorts"])
        for data in labels["episodes"]:
            if data["core"] != [*data["relays"], data["collector"]]:
                raise ValueError("Invalid core")
            truth.episodes.append(
                Episode(
                    data["relays"],
                    data["collector"],
                    data["payers"],
                    data["witnesses"],
                    datetime.fromisoformat(data["start"]),
                    datetime.fromisoformat(data["end"]),
                )
            )
        truth.validate(view)
        measures = {
            "accounts": len(view.accounts),
            "payments": len(view.payments),
            "associations": len(view.associations),
            "episodes": len(truth.episodes),
            "core_accounts": sum(len(e.relays) + 1 for e in truth.episodes),
        }
        if any(row[k] != v for k, v in measures.items()):
            raise ValueError("Manifest counts disagree")
        if split == "teaching":
            print(row["id"], measures)
            continue
        if previous is not None and view.cutoff - 8 * DAY <= previous:
            raise ValueError("Overlapping windows")
        previous = view.cutoff
        if any(p.occurred_at <= view.cutoff - 8 * DAY for p in view.payments):
            raise ValueError("Payment outside window")
        ids = {a.id for a in view.accounts} | {p.id for p in view.payments}
        ids.update(a.id for a in view.associations)
        ids.update(a.reference for a in view.associations)
        if seen & ids:
            raise ValueError("IDs overlap across populations")
        seen.update(ids)
        totals.setdefault(split, Counter()).update(measures)
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    verify_public(DATA / "public-v1")
    verify_synthetic(DATA / "relay-v1")
