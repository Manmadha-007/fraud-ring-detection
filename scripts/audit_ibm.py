"""Verify the two local IBM AML v8 source files without publishing any rows."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data" / "ibm-aml-v8"
FILES = {
    "HI-Small_Trans.csv": (
        475664283,
        "b19d39f515523373f991b689c07e11e7b0b95c17a2c27a87d91584ae16c5b040",
    ),
    "HI-Small_Patterns.txt": (
        323844,
        "2c546b5ce6009e73851f0139af053cf845f08bf92f3bc82fe1eb937dec2ef39b",
    ),
}
HEADER = [
    "Timestamp",
    "From Bank",
    "Account",
    "To Bank",
    "Account",
    "Amount Received",
    "Receiving Currency",
    "Amount Paid",
    "Payment Currency",
    "Payment Format",
    "Is Laundering",
]


def verify(path: Path) -> None:
    size, digest = FILES[path.name]
    with path.open("rb") as source:
        if (
            path.stat().st_size != size
            or hashlib.file_digest(source, "sha256").hexdigest() != digest
        ):
            raise ValueError(f"Unexpected file version or incomplete download: {path.name}")


def audit(folder: Path) -> dict[str, object]:
    for name in FILES:
        verify(folder / name)
    episodes: Counter[str] = Counter()
    patterns: Counter[tuple[str, ...]] = Counter()
    positive: Counter[tuple[str, ...]] = Counter()
    currencies: set[str] = set()
    current = ""
    with (folder / "HI-Small_Patterns.txt").open(encoding="utf-8") as source:
        for line in source:
            line = line.strip()
            if not line:
                continue
            if line.startswith("BEGIN LAUNDERING ATTEMPT - ") and not current:
                current = line.removeprefix("BEGIN LAUNDERING ATTEMPT - ").split(":")[0]
                episodes[current] += 1
            elif current and line == "END LAUNDERING ATTEMPT - " + current:
                current = ""
            elif current and len(fields := line.split(",")) == len(HEADER):
                patterns[tuple(fields)] += 1
            else:
                raise ValueError("Unexpected pattern structure")
    if current or not patterns:
        raise ValueError("Incomplete patterns")
    rows = 0
    with (folder / "HI-Small_Trans.csv").open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source)
        if next(reader) != HEADER:
            raise ValueError("Unexpected columns")
        for rows, row in enumerate(reader, 1):
            if len(row) != len(HEADER) or row[-1] not in {"0", "1"}:
                raise ValueError(f"Unexpected transaction at row {rows}")
            currencies.update((row[6], row[8]))
            if row[-1] == "1":
                positive[tuple(row)] += 1
    return {
        "source": "IBM AML v8 HI-Small",
        "synthetic": True,
        "transactions": rows,
        "distinct_currency_names": len(currencies),
        "labelled_positive": positive.total(),
        "pattern_blocks": episodes.total(),
        "blocks_by_pattern": dict(episodes),
        "pattern_rows": patterns.total(),
        "matched_positive_rows": (patterns & positive).total(),
        "unmatched_pattern_rows": (patterns - positive).total(),
        "positives_outside_patterns": (positive - patterns).total(),
        "duplicate_positive_rows": positive.total() - len(positive),
    }


if __name__ == "__main__":
    print(json.dumps(audit(ROOT), indent=2, sort_keys=True))
