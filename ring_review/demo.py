"""Small synthetic ledger for exercising API behavior without training data."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from ring_review.scenarios.records import Account, Snapshot


def scenario(name: str) -> Snapshot:
    if name in {"mixed", "settlement-only"}:
        path = Path("data/relay-v1/observed/teaching") / f"{name}.json"
        if not path.is_file():
            raise RuntimeError("Missing observed teaching view. Run npm run prepare:synthetic")
        return Snapshot.model_validate_json(path.read_bytes())
    if name != "empty":
        raise ValueError("Unknown demonstration view")
    cutoff = datetime(2025, 1, 1, tzinfo=UTC)
    return Snapshot(
        cutoff=cutoff,
        accounts=tuple(Account(id=a, opened_at=cutoff - timedelta(days=1)) for a in "abcdef"),
        payments=(),
        associations=(),
    )
