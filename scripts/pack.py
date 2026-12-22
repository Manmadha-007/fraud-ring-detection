"""Local immutable dataset directories. Do not serve these directories as web assets."""

import hashlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "data"


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dump(path: Path, content: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(content, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def checksums(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): digest(p)
        for p in sorted(root.rglob("*"))
        if p.is_file() and p != root / "checksums.json"
    }


@contextmanager
def build(destination: Path) -> Iterator[Path]:
    """Publish complete packs only. Rebuilds must match the original byte for byte."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as scratch:
        stage = Path(scratch) / "pack"
        stage.mkdir()
        yield stage
        hashes = checksums(stage)
        dump(stage / "checksums.json", hashes)
        if destination.exists():
            if hashes != checksums(destination) or digest(stage / "checksums.json") != digest(
                destination / "checksums.json"
            ):
                raise FileExistsError(f"Refusing to overwrite changed pack {destination}")
        else:
            stage.rename(destination)
