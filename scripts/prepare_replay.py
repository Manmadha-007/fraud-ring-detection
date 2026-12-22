"""Build an observation-only demonstration extract. Never read split labels."""

from datetime import UTC, datetime
from pathlib import Path

from ring_review.replay import REPLAY_PATH, SOURCE, select_neighborhood
from ring_review.scenarios.records import Snapshot


def main() -> None:
    path = Path("data/relay-v1/observed/train/world-04.json")
    if path.exists():
        source = Snapshot.model_validate_json(path.read_bytes())
    else:
        from scripts.prepare_synthetic import population

        source = population(17003, datetime(2025, 2, 9, 10, tzinfo=UTC)).snapshot()
    if source.fingerprint() != SOURCE:
        raise ValueError("Unexpected observed world-04. Check the data version.")
    view = select_neighborhood(source)
    REPLAY_PATH.parent.mkdir(parents=True, exist_ok=True)
    raw = view.model_dump_json().encode()
    if REPLAY_PATH.exists():
        if REPLAY_PATH.read_bytes() != raw:
            raise ValueError("Existing replay differs. Keep the original and check source.")
    else:
        REPLAY_PATH.write_bytes(raw)
    print("relay-v1/world-04", view.fingerprint(), len(view.payments), "settled events")


if __name__ == "__main__":
    main()
