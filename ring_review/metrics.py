"""Read only frozen, external evaluation outputs. No evaluation labels enter inference."""

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from fastapi import HTTPException
from pydantic import Field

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


def rates(hits: int, selected: int, positives: int) -> dict[str, float | None]:
    return {
        "precision": hits / selected if selected else None,
        "recall": hits / positives if positives else None,
        "f1": 2 * hits / (positives + selected) if positives + selected else None,
    }


def summarize(rows: list[Result], threshold: int, baseline: bool) -> dict[str, float | None]:
    pairs = [(r.baseline if baseline else r.score, r.positive) for r in rows]
    positives = sum(y for _, y in pairs)
    selected = [y for score, y in pairs if score * 100 >= threshold]
    return rates(sum(selected), len(selected), positives)


class Table(Input):
    version: str
    artifact_digest: str
    split: Literal["validation"]
    dataset: str
    accounts: int = Field(gt=0)
    positives: int = Field(gt=0)
    thresholds: list[list[int]] = Field(min_length=101, max_length=101)


@lru_cache(maxsize=1)
def bundled() -> Table:
    path = Path(__file__).with_name("account_metrics.json")
    table = Table.model_validate(json.loads(path.read_bytes()))
    for row in table.thresholds:
        if len(row) != 4:
            raise ValueError("Invalid threshold row")
        for hits, flags in (row[:2], row[2:]):
            if not (
                0 <= hits <= table.positives
                and 0 <= flags - hits <= table.accounts - table.positives
            ):
                raise ValueError("Invalid confusion counts")
    return table


def metrics(info: ModelInfo, threshold: int) -> dict[str, Any]:
    if not 0 <= threshold <= 100:
        raise HTTPException(422, "Threshold outside 0-100")
    source = os.getenv("RING_EVALUATION")
    if info.provider == "mock":
        return {"status": "pending"}
    try:
        result = (
            Evaluation.model_validate_json(Path(source).read_bytes()) if source else bundled()
        )
    except (OSError, ValueError):
        raise HTTPException(503, "Evaluation unavailable") from None
    if (result.version, result.artifact_digest) != (info.version, info.artifact_digest):
        return {"status": "pending"}
    if isinstance(result, Table):
        hits, count, base_hits, base_count = result.thresholds[threshold]
        return {
            "status": "ready",
            "split": result.split,
            "dataset": result.dataset,
            "version": result.version,
            "accounts": result.accounts,
            "positives": result.positives,
            "threshold": threshold,
            "model": rates(hits, count, result.positives),
            "baseline": rates(base_hits, base_count, result.positives),
            "baseline_name": "Local XGBoost",
            "selected": {"model": count, "baseline": base_count},
        }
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
