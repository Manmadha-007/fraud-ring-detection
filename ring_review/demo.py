"""Small synthetic ledger for exercising API behavior without training data."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from ring_review.scenarios.records import Account, Association, Payment, Snapshot


def scenario(name: str) -> Snapshot:
    if name in {"mixed", "settlement-only"}:
        path = Path("data/relay-v1/observed/teaching") / f"{name}.json"
        if not path.is_file():
            raise RuntimeError("Missing observed teaching view. Run npm run prepare:synthetic")
        return Snapshot.model_validate_json(path.read_bytes())
    if name == "relay":
        base = scenario("empty")
        at = base.cutoff
        transfers = tuple(
            Payment(
                id=f"tx{i}",
                kind="transfer",
                sender=a,
                receiver=b,
                occurred_at=at - timedelta(minutes=12 - i * 2),
                available_at=at,
                amount_paise=amount,
            )
            for i, (a, b, amount) in enumerate(
                [
                    ("a", "c", 50000),
                    ("b", "d", 43000),
                    ("c", "e", 47500),
                    ("d", "e", 40500),
                    ("e", "f", 85000),
                ]
            )
        )
        links = tuple(
            Association(
                id=f"link{i}",
                kind="device" if i < 2 else "beneficiary",
                account=a,
                reference="Device 07" if i < 2 else "Payee 14",
                quality=0.85,
                occurred_at=at - timedelta(hours=1),
                available_at=at,
                valid_until=at + timedelta(days=1),
            )
            for i, a in enumerate("cdcd")
        )
        return Snapshot(
            accounts=base.accounts, payments=transfers, associations=links, cutoff=at
        )
    if name != "empty":
        raise ValueError("Unknown demonstration view")
    cutoff = datetime(2025, 1, 1, tzinfo=UTC)
    return Snapshot(
        cutoff=cutoff,
        accounts=tuple(Account(id=a, opened_at=cutoff - timedelta(days=1)) for a in "abcdef"),
        payments=(),
        associations=(),
    )
