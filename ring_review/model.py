"""Observation-only inference. The export adapter owns transforms and relation maps."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from ring_review.scenarios.records import Snapshot

Score = Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)]
scores = TypeAdapter(dict[str, Score])


class ModelInfo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    provider: Literal["mock", "graphsage"]
    version: str = Field(min_length=1)
    artifact_digest: str | None = None


class ModelProvider(Protocol):
    @property
    def info(self) -> ModelInfo: ...
    def predict(self, snapshot: Snapshot) -> dict[str, float]: ...


@dataclass(frozen=True)
class MockModelProvider:
    scenario: str = "normal"

    def __post_init__(self) -> None:
        if self.scenario not in ("normal", "suspicious", "critical"):
            raise ValueError("Unknown mock scenario")

    @property
    def info(self) -> ModelInfo:
        return ModelInfo(provider="mock", version=f"mock-v1-{self.scenario}")

    def predict(self, snapshot: Snapshot) -> dict[str, float]:
        value = {"normal": 0.1, "suspicious": 0.6, "critical": 0.95}[self.scenario]
        return {a.id: value for a in snapshot.accounts}


@dataclass(frozen=True)
class Export:
    version: str
    digest: str
    infer: Callable[[Snapshot], dict[str, float]]


Loader = Callable[[Path], Export]


class GraphSAGEProvider:
    def __init__(self, bundle: Path, loader: Loader | None):
        if not bundle.is_dir() or not any(bundle.iterdir()):
            raise RuntimeError("GraphSAGE artifacts missing")
        if loader is None:
            raise RuntimeError("GraphSAGE export adapter missing")
        export = loader(bundle)
        if not export.digest:
            raise ValueError("Missing artifact digest")
        self.info = ModelInfo(
            provider="graphsage", version=export.version, artifact_digest=export.digest
        )
        self._infer = export.infer

    def predict(self, snapshot: Snapshot) -> dict[str, float]:
        result = scores.validate_python(self._infer(snapshot), strict=True)
        if result.keys() != {a.id for a in snapshot.accounts}:
            raise ValueError("Incomplete or unknown account predictions")
        return result
