"""Versioned demo aggregates. Compare-and-swap protects competing tabs and workers."""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field

from ring_review.demo import scenario
from ring_review.exposure import DEFAULT_EXPOSURE, ExposurePolicy
from ring_review.model import MockModelProvider, ModelProvider
from ring_review.payments import Attempt, Conflict, Ledger, Policy, Review
from ring_review.replay import Replay
from ring_review.scenarios.records import Snapshot


class Book(BaseModel):
    replay: Replay | None = None
    view: Snapshot
    attempts: list[Attempt] = Field(default_factory=list)
    reviews: dict[str, Review] = Field(default_factory=dict)


class Workspace(BaseModel):
    schema_version: Literal[1] = 1
    active: str
    books: dict[str, Book]
    policy: Policy
    mock: Literal["normal", "suspicious", "critical"] = "normal"

    def open(
        self, model: ModelProvider, exposure_policy: ExposurePolicy = DEFAULT_EXPOSURE
    ) -> Ledger:
        book = self.books[self.active]
        provider = (
            MockModelProvider(self.mock) if isinstance(model, MockModelProvider) else model
        )
        ledger = Ledger(book.view, provider, self.policy, exposure_policy)
        ledger.attempts = {a.id: a for a in book.attempts}
        ledger.requests = {a.payment.request_id: a.id for a in book.attempts}
        ledger.reviews = book.reviews.copy()
        return ledger

    def capture(self, ledger: Ledger) -> None:
        self.books[self.active] = Book(
            replay=self.books[self.active].replay,
            view=ledger.view,
            attempts=list(ledger.attempts.values()),
            reviews=ledger.reviews,
        )


def initial(model: ModelProvider) -> Workspace:
    name = os.getenv("RING_VIEW", "empty")
    return Workspace.model_validate(
        dict(
            active=name,
            books={name: Book(view=scenario(name))},
            policy=Policy(
                verify=int(os.getenv("RING_VERIFY", "50")),
                hold=int(os.getenv("RING_HOLD", "85")),
            ),
            mock=model.scenario if isinstance(model, MockModelProvider) else "normal",
        )
    )


class Store:
    def __init__(self, path: Path | None, hosted: bool):
        self.hosted = hosted
        self.path = path
        self.memory = (
            sqlite3.connect(":memory:", check_same_thread=False)
            if not path and not hosted
            else None
        )
        if not hosted:
            if path:
                path.parent.mkdir(parents=True, exist_ok=True)
            with self.connection() as db:
                db.execute("""CREATE TABLE IF NOT EXISTS workspace_v1(
                    id INTEGER PRIMARY KEY CHECK(id=1),revision INTEGER NOT NULL,
                    payload TEXT NOT NULL)""")

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        if self.memory is not None:
            with self.memory:
                yield self.memory
        elif self.path:
            db = sqlite3.connect(self.path)
            try:
                with db:
                    yield db
            finally:
                db.close()
        else:
            raise RuntimeError("Missing local storage")

    async def remote(
        self, auth: str, revision: int = 0, payload: str | None = None, admin: bool = False
    ) -> tuple[int, str] | None:
        proof = os.getenv("RING_STORAGE_PROOF", "")
        if len(proof) < 32:
            raise HTTPException(503, "Storage unavailable")
        headers = {
            "Authorization": auth,
            "apikey": os.environ["SUPABASE_PUBLISHABLE_KEY"],
            "x-ring-proof": proof,
            "x-ring-action": "review" if admin else "pay",
            "Prefer": "return=representation",
        }
        url = os.environ["SUPABASE_URL"] + "/rest/v1/ring_workspaces"
        try:
            async with httpx.AsyncClient(headers=headers, timeout=10) as client:
                if payload is None:
                    r = await client.get(url, params={"select": "revision,payload"})
                else:
                    data = {"revision": revision + 1, "payload": payload}
                    if revision:
                        r = await client.patch(
                            url, params={"revision": f"eq.{revision}"}, json=data
                        )
                    else:
                        r = await client.post(url, json=data)
                    if r.status_code == 409:
                        raise Conflict
                r.raise_for_status()
                rows = r.json()
                if not rows:
                    return None
                return int(rows[0]["revision"]), str(rows[0]["payload"])
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise HTTPException(503, "Storage unavailable") from None

    async def load(self, auth: str, model: ModelProvider) -> tuple[int, Workspace]:
        if self.hosted:
            row = await self.remote(auth)
        else:
            with self.connection() as db:
                row = db.execute(
                    "SELECT revision,payload FROM workspace_v1 WHERE id=1"
                ).fetchone()
        if row is None:
            return 0, initial(model)
        return row[0], Workspace.model_validate_json(row[1])

    async def save(self, auth: str, revision: int, state: Workspace, admin: bool) -> None:
        payload = state.model_dump_json()
        if len(payload.encode()) > 4000000:
            raise HTTPException(413, "Demo storage limit reached")
        if self.hosted:
            if await self.remote(auth, revision, payload, admin) is None:
                raise Conflict
        else:
            with self.connection() as db:
                if revision:
                    result = db.execute(
                        "UPDATE workspace_v1 SET revision=revision+1,payload=? "
                        "WHERE id=1 AND revision=?",
                        (payload, revision),
                    )
                else:
                    result = db.execute(
                        "INSERT OR IGNORE INTO workspace_v1 VALUES(1,1,?)", (payload,)
                    )
                if result.rowcount != 1:
                    raise Conflict


def balances(ledger: Ledger) -> dict[str, int]:
    # Historic observations predate the simulated wallet's opening balance.
    funds = {a.id: 1000000 for a in ledger.view.accounts}
    for a in ledger.attempts.values():
        if a.status == "settled":
            funds[a.payment.sender] -= a.payment.amount_paise
            funds[a.payment.receiver] += a.payment.amount_paise
    return funds
