"""Read only frozen, external evaluation outputs. No evaluation labels enter inference."""

import os
from pathlib import Path
from typing import Any, Literal

from fastapi import HTTPException
from pydantic import Field, ValidationError

from ring_review.model import ModelInfo, Score
from ring_review.payments import Input


class Result(Input):
    positive: bool
    score: Score
    baseline: Score


class Evaluation(Input):
    version: str
    artifact_digest: str
    split: Literal["validation", "test"]
    dataset: str
    rows: list[Result] = Field(min_length=1)


def summarize(rows: list[Result], threshold: int, baseline: bool) -> dict[str, float | None]:
    pairs = [(r.baseline if baseline else r.score, r.positive) for r in rows]
    positives = sum(y for _, y in pairs)
    selected = [y for score, y in pairs if score * 100 >= threshold]
    hits = sum(selected)
    return {
        "precision": hits / len(selected) if selected else None,
        "recall": hits / positives if positives else None,
        "f1": 2 * hits / (positives + len(selected)) if positives + len(selected) else None,
    }


def metrics(info: ModelInfo, threshold: int) -> dict[str, Any]:
    if not 0 <= threshold <= 100:
        raise HTTPException(422, "Threshold outside 0-100")
    source = os.getenv("RING_EVALUATION")
    if info.provider == "mock" or not source:
        return {"status": "pending"}
    try:
        result = Evaluation.model_validate_json(Path(source).read_bytes())
    except (OSError, ValidationError):
        raise HTTPException(503, "Evaluation unavailable") from None
    if (result.version, result.artifact_digest) != (info.version, info.artifact_digest):
        return {"status": "pending"}
    return {
        "status": "ready",
        "split": result.split,
        "dataset": result.dataset,
        "version": result.version,
        "accounts": len(result.rows),
        "threshold": threshold,
        "model": summarize(result.rows, threshold, False),
        "baseline": summarize(result.rows, threshold, True),
    }
