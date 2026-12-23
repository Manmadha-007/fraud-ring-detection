"""Persistent local or authenticated hosted synthetic workspaces."""

import asyncio
import os
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import Field, ValidationError
from starlette.websockets import WebSocketDisconnect

from ring_review.captures import TTL, Captures, Upload, Viewer
from ring_review.demo import scenario
from ring_review.exposure import ExposurePolicy
from ring_review.inspection import network
from ring_review.jury import JurySessions
from ring_review.metrics import metrics
from ring_review.model import GraphSAGEProvider, Loader, MockModelProvider, ModelProvider
from ring_review.payments import (
    Attempt,
    Conflict,
    Decision,
    Input,
    Ledger,
    Policy,
    RequestPayment,
    Review,
    VerificationRecord,
)
from ring_review.replay import REPLAY_PATH
from ring_review.replay import fresh as create_replay
from ring_review.scenarios.records import Snapshot
from ring_review.session import identity
from ring_review.storage import Book, Store, Workspace, balances


class Verification(Input):
    approve: bool


def configured_model(loader: Loader | None) -> ModelProvider:
    mode = os.getenv("RING_MODEL", "graphsage" if loader is not None else "mock")
    if mode == "mock":
        return MockModelProvider(os.getenv("RING_MOCK_SCENARIO", "normal"))
    if mode == "graphsage":
        return GraphSAGEProvider(Path(os.getenv("RING_BUNDLE", "models/graphsage")), loader)
    raise ValueError("Unknown RING_MODEL")


class Settings(Input):
    policy: Policy
    mock: Literal["normal", "suspicious", "critical"] | None = None


class Selection(Input):
    name: str = Field(pattern="^[a-zA-Z0-9_-]{1,32}$")


@dataclass
class Context:
    uid: str
    auth: str
    admin: bool
    revision: int
    state: Workspace
    ledger: Ledger

    def require_admin(self) -> None:
        if not self.admin:
            raise HTTPException(403, "Investigator access required")


def attach(
    app: FastAPI, hosted: bool, loader: Loader | None, path: Path | None, origin: str | None
) -> None:
    photos = Captures(None if hosted else os.getenv("RING_CAPTURE_CONFIG"))
    app.state.photos = photos.config is not None
    model = configured_model(loader)
    exposure_policy = ExposurePolicy.model_validate_json(
        os.getenv("RING_EXPOSURE_POLICY", "{}")
    )
    prediction = "idle"

    @app.get("/v1/model")
    async def status() -> dict[str, object]:
        return {**model.info.model_dump(), "available": True, "prediction": prediction}

    if hosted and not os.getenv("RING_STORAGE_PROOF"):
        return
    store = Store(path, hosted)
    jury = JurySessions()
    app.state.jury = jury
    cookie = secrets.token_urlsafe()
    csrf = secrets.token_urlsafe()
    listeners: dict[asyncio.Queue[dict[str, str]], str] = {}
    phases: set[asyncio.Queue[dict[str, str]]] = set()
    snapshots: set[asyncio.Queue[dict[str, str]]] = set()
    results: set[asyncio.Queue[dict[str, str]]] = set()
    in_flight: set[tuple[str, str]] = set()
    local_admin = os.getenv("RING_LOCAL_ROLE", "investigator") == "investigator"

    def publish(
        ctx: Context, kind: str, key: str, state: str, decision: str | None = None
    ) -> None:
        for queue, owner in listeners.items():
            if owner != ctx.uid or (kind in {"attempt", "assessment"} and queue not in phases):
                continue
            # Result subscribers get the saved assessment with the payment itself.
            if queue in results and kind in {"assessment", "alert"}:
                continue
            if queue.full():
                queue.get_nowait()
            event = {"event": kind, "id": key, "status": state}
            if (kind == "attempt" and queue in snapshots) or (
                kind == "payment" and queue in results
            ):
                event["view"] = ctx.state.active
                event["attempt"] = ctx.ledger.attempts[key].model_dump_json()
                if queue in results:
                    event["revision"] = str(ctx.revision)
            if decision:
                event["decision"] = decision
            queue.put_nowait(event)

    def valid_origin(connection: Request | WebSocket) -> bool:
        expected = (
            origin
            if hosted
            else connection.scope.get("demo_origin", "http://" + connection.headers["host"])
        )
        return connection.headers.getlist("origin") == [expected]

    if not hosted:

        @app.get("/v1/demo")
        async def demo(request: Request, response: Response) -> dict[str, str]:
            if request.headers.get("x-demo") != "local":
                raise HTTPException(403, "Local demo header required")
            response.set_cookie(
                "ring_demo",
                cookie,
                httponly=True,
                secure="demo_origin" in request.scope,
                samesite="strict",
                path="/v1",
            )
            if photos.config and not request.cookies.get("ring_sender"):
                response.set_cookie(
                    "ring_sender",
                    secrets.token_urlsafe(),
                    httponly=True,
                    secure="demo_origin" in request.scope,
                    samesite="strict",
                    path="/v1",
                )
            return {
                "csrf": csrf,
                "role": "simulated-investigator" if local_admin else "payment",
            }

        @app.post("/v1/demo/logout")
        async def logout(request: Request, response: Response) -> dict[str, bool]:
            # Also allow logout from the read-only replay, which may have no demo cookie.
            if request.headers.get("x-demo") != "local" or not valid_origin(request):
                raise HTTPException(403, "Invalid local origin")
            for name in ("ring_demo", "ring_sender"):
                response.delete_cookie(
                    name,
                    path="/v1",
                    secure="demo_origin" in request.scope,
                    httponly=True,
                    samesite="strict",
                )
            return {"signed_out": True}

    if hosted:

        @app.post("/v1/jury")
        async def start_jury(request: Request) -> dict[str, str]:
            if (
                not valid_origin(request)
                or request.headers.get("content-type") != "application/json"
            ):
                raise HTTPException(403, "Invalid jury request")
            return {"token": jury.start()}

        @app.post("/v1/jury/logout")
        async def end_jury(request: Request) -> bool:
            auth = request.headers.get("authorization", "")
            if not valid_origin(request) or not jury.lookup(auth):
                raise HTTPException(403, "Invalid jury request")
            del jury.sessions[auth]
            return True

    async def authenticate(auth: str) -> tuple[str, bool]:
        profile = jury.lookup(auth)
        if profile:
            return profile.uid, True
        uid, actor = await identity(auth)
        return uid, actor.role == "investigator"

    def storage(auth: str) -> Store:
        profile = jury.lookup(auth) if hosted else None
        return profile.store if profile else store

    async def principal(request: Request) -> tuple[str, bool]:
        auth = request.headers.get("authorization", "")
        if hosted:
            return await authenticate(auth)
        else:
            if request.cookies.get("ring_demo") != cookie:
                raise HTTPException(401, "Start a local demo session")
            uid, admin = "local", local_admin
        return uid, admin

    async def access(request: Request) -> Context:
        uid, admin = await principal(request)
        auth = request.headers.get("authorization", "")
        if request.method == "POST":
            if not valid_origin(request) or (
                not hosted and request.headers.get("x-csrf-token") != csrf
            ):
                raise HTTPException(403, "Invalid origin or session")
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                raise HTTPException(415, "JSON required")
        revision, state = await storage(auth).load(auth, model)
        if (
            request.method == "POST"
            and request.headers.get("x-view", state.active) != state.active
        ):
            raise Conflict
        if (
            request.method == "POST"
            and request.url.path != "/v1/payments"
            and any(a.status == "pending" for a in state.books[state.active].attempts)
        ):
            raise Conflict
        return Context(uid, auth, admin, revision, state, state.open(model, exposure_policy))

    async def save(ctx: Context, admin: bool = False) -> None:
        if admin:
            ctx.require_admin()
        await storage(ctx.auth).save(ctx.auth, ctx.revision, ctx.state, admin)
        ctx.revision += 1

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, error: RequestValidationError) -> JSONResponse:
        return JSONResponse({"detail": "Invalid demo request"}, 422)

    @app.exception_handler(Conflict)
    async def conflict(request: Request, error: Conflict) -> JSONResponse:
        return JSONResponse(
            {"detail": "State changed or request conflict. Refresh and retry."}, 409
        )

    router = APIRouter(prefix="/v1")

    @router.get("/ledger")
    async def history(ctx: Annotated[Context, Depends(access)]) -> Snapshot:
        return ctx.ledger.view

    @router.get("/workspace")
    async def workspace(
        request: Request, ctx: Annotated[Context, Depends(access)]
    ) -> dict[str, Any]:
        s = ctx.state
        choices = list(dict.fromkeys([*s.books, "empty", "relay"]))
        if not hosted:
            for name in ("empty", "mixed", "settlement-only"):
                if name not in choices and (
                    name == "empty"
                    or Path(f"data/relay-v1/observed/teaching/{name}.json").exists()
                ):
                    choices.append(name)
        return {
            "admin": ctx.admin,
            "active": s.active,
            "replay": s.books[s.active].replay,
            "can_replay": not hosted and REPLAY_PATH.is_file(),
            "choices": choices,
            "model": ctx.ledger.model.info,
            "policy": s.policy,
            "capture_public": photos.config.public if photos.config else None,
            "available_captures": list(photos.images) if ctx.admin else [],
            "capture_eligible": [
                k for k, v in photos.owners.items() if v == request.cookies.get("ring_sender")
            ],
            "balances": balances(ctx.ledger),
            "payments": list(reversed(ctx.ledger.attempts.values())),
            "reviews": ctx.ledger.reviews if ctx.admin else {},
            "revision": ctx.revision,
        }

    @router.get("/payments/{key}")
    async def lookup(key: str, ctx: Annotated[Context, Depends(access)]) -> Attempt:
        if key not in ctx.ledger.attempts:
            raise HTTPException(404, "Unknown payment")
        return ctx.ledger.attempts[key]

    @router.post("/payments")
    async def initiate(
        request: Request, payment: RequestPayment, ctx: Annotated[Context, Depends(access)]
    ) -> Attempt:
        nonlocal prediction
        ledger = ctx.ledger
        fresh = payment.request_id not in ledger.requests
        if fresh and balances(ledger).get(payment.sender, 0) < payment.amount_paise:
            raise HTTPException(422, "Invalid account or insufficient demo funds")
        try:
            item = ledger.begin(payment)
        except ValueError:
            raise HTTPException(422, "Invalid endpoints") from None
        if item.status == "pending":
            flight = (ctx.uid, item.id)
            if flight in in_flight:
                return item
            in_flight.add(flight)
            try:
                if fresh:
                    ctx.state.capture(ledger)
                    await save(ctx)
                    if photos.config and request.cookies.get("ring_sender"):
                        photos.owners[item.id] = request.cookies["ring_sender"]
                publish(ctx, "attempt", item.id, "pending")
                item = await asyncio.to_thread(ledger.complete, item)
                ctx.state.capture(ledger)
                await save(ctx)
                prediction = ledger.prediction
                publish(ctx, "payment", item.id, item.status)
                publish(
                    ctx,
                    "assessment",
                    item.id,
                    item.status,
                    item.assessment.decision if item.assessment else "failed",
                )
                if item.id in ledger.alerts():
                    publish(ctx, "alert", item.id, "open")
            finally:
                in_flight.discard(flight)
        if item.status not in ("pending", "verification_required"):
            photos.owners.pop(item.id, None)
        if item.status == "failed":
            raise HTTPException(503, {"message": "Inference failed", "id": item.id})
        return item

    def owner(request: Request, key: str) -> None:
        if not photos.config or photos.owners.get(key) != request.cookies.get(
            "ring_sender", ""
        ):
            raise HTTPException(403, "Use the browser that started this payment")

    @router.post("/captures")
    async def capture(
        key: str, body: Upload, request: Request, ctx: Annotated[Context, Depends(access)]
    ) -> VerificationRecord:
        owner(request, key)
        item = await lookup(key, ctx)
        if item.status != "verification_required" or item.verification or key in photos.images:
            raise Conflict
        now = datetime.now(UTC)
        record = VerificationRecord(
            transaction_id=item.id,
            account_id=item.payment.sender,
            recorded_at=now,
            expires_at=now + timedelta(seconds=TTL),
            capture_status="submitted",
            outcome="awaiting_confirmation",
        )
        photos.add(key, body)
        ctx.ledger.attempts[key] = item.model_copy(update={"verification": record})
        ctx.state.capture(ctx.ledger)
        try:
            await save(ctx)
        except BaseException:
            photos.drop(key)
            raise
        publish(ctx, "verification", key, "submitted")
        return record

    @router.post("/captures/{key}/view")
    async def view_photo(
        key: str, viewer: Viewer, ctx: Annotated[Context, Depends(access)]
    ) -> Upload:
        ctx.require_admin()
        photos.authorize(viewer)
        item = await lookup(key, ctx)
        record = item.verification
        if (
            key not in photos.images
            or not record
            or not record.expires_at
            or record.expires_at <= datetime.now(UTC)
            or record.capture_status != "submitted"
        ):
            raise HTTPException(410, "Capture no longer available")
        return photos.images[key]

    @router.post("/captures/{key}/remove")
    async def remove_photo(
        key: str, request: Request, ctx: Annotated[Context, Depends(access)]
    ) -> None:
        owner(request, key)
        item = await lookup(key, ctx)
        if not item.verification or item.status != "verification_required":
            raise Conflict
        photos.drop(key)
        ctx.ledger.attempts[key] = item.model_copy(
            update={
                "verification": item.verification.model_copy(
                    update={"capture_status": "removed", "expires_at": None}
                )
            }
        )
        ctx.state.capture(ctx.ledger)
        await save(ctx)
        publish(ctx, "verification", key, "removed")

    @router.post("/payments/{key}/verify")
    async def verify(
        request: Request,
        key: str,
        verification: Verification,
        ctx: Annotated[Context, Depends(access)],
    ) -> Attempt:
        prior = await lookup(key, ctx)
        if key in photos.owners:
            owner(request, key)
        if (
            verification.approve
            and balances(ctx.ledger)[prior.payment.sender] < prior.payment.amount_paise
        ):
            raise HTTPException(422, "Insufficient demo funds")
        item = ctx.ledger.verify(key, verification.approve)
        record = prior.verification or VerificationRecord(
            transaction_id=key,
            account_id=prior.payment.sender,
            recorded_at=datetime.now(UTC),
            capture_status="skipped",
            outcome="awaiting_confirmation",
        )
        record = record.model_copy(
            update={"outcome": "approved" if verification.approve else "declined"}
        )
        if not verification.approve and record.capture_status == "submitted":
            record = record.model_copy(update={"capture_status": "removed", "expires_at": None})
        item = item.model_copy(update={"verification": record})
        ctx.ledger.attempts[key] = item
        ctx.state.capture(ctx.ledger)
        await save(ctx)
        photos.owners.pop(key, None)
        if not verification.approve:
            photos.drop(key)
        publish(ctx, "payment", key, item.status)
        return item

    @router.get("/alerts")
    async def alerts(ctx: Annotated[Context, Depends(access)]) -> list[str]:
        ctx.require_admin()
        return ctx.ledger.alerts()

    @router.get("/alerts/{key}/evidence")
    async def evidence(key: str, ctx: Annotated[Context, Depends(access)]) -> Attempt:
        if key not in await alerts(ctx):
            raise HTTPException(404, "Unknown alert")
        return await lookup(key, ctx)

    @router.post("/alerts/{key}/decisions")
    async def decide(
        key: str, decision: Decision, ctx: Annotated[Context, Depends(access)]
    ) -> Review:
        await evidence(key, ctx)
        fresh = key not in ctx.ledger.reviews
        result = ctx.ledger.review(
            key, decision, ctx.uid if hosted else "simulated-investigator"
        )
        if fresh:
            ctx.state.capture(ctx.ledger)
            await save(ctx, True)
            publish(ctx, "review", key, decision.disposition)
        return result

    @router.get("/alerts/{key}/history")
    async def reviews(key: str, ctx: Annotated[Context, Depends(access)]) -> list[Review]:
        await evidence(key, ctx)
        return [ctx.ledger.reviews[key]] if key in ctx.ledger.reviews else []

    @router.get("/graph")
    async def graph(
        ctx: Annotated[Context, Depends(access)], account: str | None = None
    ) -> dict[str, Any]:
        ctx.require_admin()
        return network(ctx.ledger, account)

    @router.get("/graph/{collection}")
    async def detail(
        collection: Literal["nodes", "edges"],
        key: str,
        ctx: Annotated[Context, Depends(access)],
    ) -> dict[str, Any]:
        data = await graph(ctx)
        for entry in data[collection]:
            if entry["id"] == key:
                return dict(entry)
        raise HTTPException(404, "Unknown graph element")

    @router.post("/settings")
    async def settings(body: Settings, ctx: Annotated[Context, Depends(access)]) -> Policy:
        ctx.require_admin()
        if body.mock:
            if not isinstance(model, MockModelProvider):
                raise Conflict
            ctx.state.mock = body.mock
        ctx.state.policy = body.policy
        await save(ctx, True)
        publish(ctx, "settings", ctx.state.active, "updated")
        return body.policy

    @router.post("/scenarios/replay")
    async def replay(ctx: Annotated[Context, Depends(access)]) -> str:
        ctx.require_admin()
        if hosted or not REPLAY_PATH.is_file():
            raise HTTPException(404, "Prepare the local historical replay first")
        source = Snapshot.model_validate_json(REPLAY_PATH.read_bytes())
        if (
            source.fingerprint()
            != "49c70dbabc88f33c42e30eec6357e50158d382030095a1406e65171e0809086e"
        ):
            raise HTTPException(409, "Unexpected historical data version")
        view, meta = create_replay(source)
        name = "history-" + meta.payer[:12]
        ctx.state.books[name] = Book(view=view, replay=meta)
        return await select(Selection(name=name), ctx)

    @router.post("/scenarios/select")
    async def select(body: Selection, ctx: Annotated[Context, Depends(access)]) -> str:
        ctx.require_admin()
        if body.name not in ctx.state.books:
            if hosted and body.name not in {"relay", "empty"}:
                raise HTTPException(404, "Unknown scenario")
            try:
                ctx.state.books[body.name] = Book(view=scenario(body.name))
            except (RuntimeError, ValueError):
                raise HTTPException(404, "Unknown scenario") from None
        ctx.state.active = body.name
        await save(ctx, True)
        photos.clear()
        publish(ctx, "scenario", body.name, "selected")
        return body.name

    @router.post("/scenarios/upload")
    async def upload(
        name: str, request: Request, ctx: Annotated[Context, Depends(access)]
    ) -> str:
        ctx.require_admin()
        if hosted and jury.lookup(ctx.auth):
            raise HTTPException(403, "Use the built-in jury scenarios")
        try:
            selection = Selection(name=name)
            view = Snapshot.model_validate_json(await request.body())
        except ValidationError:
            raise HTTPException(422, "Expected a synthetic Snapshot v1") from None
        if (
            not 2 <= len(view.accounts) <= 100
            or len(view.payments) + len(view.associations) > 300
        ):
            raise HTTPException(422, "Expected 2-100 accounts and at most 300 observations")
        if (
            name in {"mixed", "settlement-only", "empty", "relay", *ctx.state.books}
            or sum(book.replay is None for book in ctx.state.books.values()) >= 8
        ):
            raise Conflict
        ctx.state.books[name] = Book(view=view)
        return await select(selection, ctx)

    @router.get("/metrics")
    async def evaluation(
        actor: Annotated[tuple[str, bool], Depends(principal)], threshold: int = 50
    ) -> dict[str, Any]:
        # Frozen evaluation is independent of a user's ledger and scenario.
        if not actor[1]:
            raise HTTPException(403, "Investigator access required")
        return metrics(model.info, threshold)

    app.include_router(router)

    @app.websocket("/v1/events")
    async def events(socket: WebSocket) -> None:
        if (
            not valid_origin(socket)
            or len(listeners) >= 16
            or (not hosted and socket.cookies.get("ring_demo") != cookie)
        ):
            await socket.close(code=1008)
            return
        await socket.accept()
        uid = "local"
        if hosted:
            try:
                token = await asyncio.wait_for(socket.receive_text(), 5)
                uid, _ = await authenticate(token)
            except (HTTPException, TimeoutError, WebSocketDisconnect):
                await socket.close(code=1008)
                return
        queue: asyncio.Queue[dict[str, str]] = asyncio.Queue(maxsize=32)

        async def forward() -> None:
            try:
                while True:
                    message = await queue.get()
                    if hosted:
                        await authenticate(token)
                    await socket.send_json(message)
            except HTTPException:
                await socket.close(code=1008)
            except WebSocketDisconnect:
                return

        if socket.query_params.get("phases") == "1":
            phases.add(queue)
            if socket.query_params.get("snapshot") == "1":
                snapshots.add(queue)
                if socket.query_params.get("results") == "1":
                    results.add(queue)
        listeners[queue] = uid
        try:
            async with asyncio.TaskGroup() as tasks:
                sender = tasks.create_task(forward())
                try:
                    if (await socket.receive())["type"] != "websocket.disconnect":
                        await socket.close(code=1008)
                finally:
                    sender.cancel()
        finally:
            listeners.pop(queue, None)
            snapshots.discard(queue)
            results.discard(queue)
            phases.discard(queue)
