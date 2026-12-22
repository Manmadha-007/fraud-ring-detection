"""Verify both local IBM AML v8 Small sources without publishing any rows."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data" / "ibm-aml-v8"
FILES = {
    "HI-Small_accounts.csv": (
        34053187,
        "786808526e33cfc441212dd6fccda7edfc24172149bed59c6ef59b186836b014",
    ),
    "LI-Small_Trans.csv": (
        650422357,
        "f7a9940339c78b5d1476071505b5867c0f5319640b9c4279d13f531bf965319d",
    ),
    "LI-Small_accounts.csv": (
        47248016,
        "f51322afe81859fefc58b09cae6068dbdacce78cd9dfb9ef2b693e5190ec4718",
    ),
    "LI-Small_Patterns.txt": (
        99156,
        "734c15b7ff4be1a04a3529bd1524b92c1e8b62289d3ce4881423596ee47a208f",
    ),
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


def bank_key(value: str) -> str:
    """Normalize only numeric bank padding for joins. Never coerce account strings."""
    if not value.isascii() or not value.isdecimal():
        raise ValueError("Invalid bank code")
    return value.lstrip("0") or "0"


def audit(folder: Path, subset: str = "HI-Small") -> dict[str, object]:
    for name in FILES:
        if name.startswith(subset + "_"):
            verify(folder / name)
    accounts: set[tuple[str, str]] = set()
    with (folder / f"{subset}_accounts.csv").open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source)
        if next(reader) != [
            "Bank Name",
            "Bank ID",
            "Account Number",
            "Entity ID",
            "Entity Name",
        ]:
            raise ValueError("Unexpected account columns")
        for account in reader:
            if len(account) != 5 or not account[1] or not account[2]:
                raise ValueError("Missing account or bank ID")
            key = (bank_key(account[1]), account[2])
            if key in accounts:
                raise ValueError("Duplicate bank/account combination")
            accounts.add(key)
    spellings: dict[str, set[str]] = {}
    missing = 0
    episodes: Counter[str] = Counter()
    patterns: Counter[tuple[str, ...]] = Counter()
    positive: Counter[tuple[str, ...]] = Counter()
    currencies: set[str] = set()
    current = ""
    with (folder / f"{subset}_Patterns.txt").open(encoding="utf-8") as source:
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
    with (folder / f"{subset}_Trans.csv").open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source)
        if next(reader) != HEADER:
            raise ValueError("Unexpected columns")
        for rows, row in enumerate(reader, 1):
            if len(row) != len(HEADER) or row[-1] not in {"0", "1"}:
                raise ValueError(f"Unexpected transaction at row {rows}")
            sender, receiver = bank_key(row[1]), bank_key(row[3])
            spellings.setdefault(sender, set()).add(row[1])
            spellings.setdefault(receiver, set()).add(row[3])
            if (sender, row[2]) not in accounts or (receiver, row[4]) not in accounts:
                missing += 1
            currencies.update((row[6], row[8]))
            if row[-1] == "1":
                positive[tuple(row)] += 1
    return {
        "source": f"IBM AML v8 {subset}",
        "accounts": len(accounts),
        "transfers_with_missing_endpoint": missing,
        "multiple_bank_spellings": sum(len(names) > 1 for names in spellings.values()),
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
    print(
        json.dumps(
            [audit(ROOT, prefix) for prefix in ("HI-Small", "LI-Small")],
            indent=2,
            sort_keys=True,
        )
    )
