"""Loopback-only demo API. Hosted writes require separate membership and RLS policies."""

import asyncio
import os
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.websockets import WebSocketDisconnect

from ring_review.demo import scenario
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
)
from ring_review.scenarios.records import Snapshot


class Verification(Input):
    approve: bool


def configured_model(loader: Loader | None) -> ModelProvider:
    mode = os.getenv("RING_MODEL", "graphsage" if loader is not None else "mock")
    if mode == "mock":
        return MockModelProvider(os.getenv("RING_MOCK_SCENARIO", "normal"))
    if mode == "graphsage":
        return GraphSAGEProvider(Path(os.getenv("RING_BUNDLE", "models/graphsage")), loader)
    raise ValueError("Unknown RING_MODEL")


def attach(app: FastAPI, hosted: bool, loader: Loader | None) -> None:
    model = configured_model(loader)
    ledger = Ledger(
        scenario("empty" if hosted else os.getenv("RING_VIEW", "empty")),
        model,
        Policy(
            verify=int(os.getenv("RING_VERIFY", "50")), hold=int(os.getenv("RING_HOLD", "85"))
        ),
    )

    @app.get("/v1/model")
    async def status() -> dict[str, object]:
        return {**model.info.model_dump(), "available": True, "prediction": ledger.prediction}

    if hosted:
        return

    session = secrets.token_urlsafe()
    csrf = secrets.token_urlsafe()
    listeners: set[asyncio.Queue[dict[str, str]]] = set()

    def publish(kind: str, key: str, state: str) -> None:
        for queue in listeners:
            if queue.full():
                queue.get_nowait()
            queue.put_nowait({"event": kind, "id": key, "status": state})

    @app.get("/v1/demo")
    async def demo(request: Request, response: Response) -> dict[str, str]:
        if request.headers.get("x-demo") != "local":
            raise HTTPException(403, "Local demo header required")
        response.set_cookie("ring_demo", session, httponly=True, samesite="strict", path="/v1")
        return {"csrf": csrf, "role": "simulated-investigator"}

    async def authorize(request: Request) -> None:
        if request.cookies.get("ring_demo") != session:
            raise HTTPException(401, "Start a local demo session")
        if request.method == "POST":
            if (
                request.headers.get("origin") != "http://" + request.headers["host"]
                or request.headers.get("x-csrf-token") != csrf
            ):
                raise HTTPException(403, "Invalid origin or session")
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                raise HTTPException(415, "JSON required")

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, error: RequestValidationError) -> JSONResponse:
        return JSONResponse({"detail": "Invalid demo request"}, status_code=422)

    @app.exception_handler(Conflict)
    async def conflict(request: Request, error: Conflict) -> JSONResponse:
        return JSONResponse({"detail": "Duplicate, invalid transition or demo full"}, 409)

    router = APIRouter(prefix="/v1", dependencies=[Depends(authorize)])

    @router.get("/ledger")
    async def history() -> Snapshot:
        return ledger.view

    @router.get("/payments/{key}")
    async def lookup(key: str) -> Attempt:
        if key not in ledger.attempts:
            raise HTTPException(404, "Unknown payment")
        return ledger.attempts[key]

    @router.post("/payments")
    async def initiate(payment: RequestPayment) -> Attempt:
        fresh = payment.request_id not in ledger.requests
        try:
            item = ledger.initiate(payment)
        except ValueError:
            raise HTTPException(422, "Invalid endpoints") from None
        if fresh:
            publish("payment", item.id, item.status)
            if item.id in ledger.alerts():
                publish("alert", item.id, "open")
        if item.status == "failed":
            raise HTTPException(503, {"message": "Inference failed", "id": item.id})
        return item

    @router.post("/payments/{key}/verify")
    async def verify(key: str, verification: Verification) -> Attempt:
        await lookup(key)
        item = ledger.verify(key, verification.approve)
        publish("payment", key, item.status)
        return item

    @router.get("/alerts")
    async def alerts() -> list[str]:
        return ledger.alerts()

    @router.get("/alerts/{key}/evidence")
    async def evidence(key: str) -> Attempt:
        if key not in ledger.alerts():
            raise HTTPException(404, "Unknown alert")
        return await lookup(key)

    @router.post("/alerts/{key}/decisions")
    async def decide(key: str, decision: Decision) -> Review:
        await evidence(key)
        fresh = key not in ledger.reviews
        result = ledger.review(key, decision)
        if fresh:
            publish("review", key, decision.disposition)
        return result

    @router.get("/alerts/{key}/history")
    async def reviews(key: str) -> list[Review]:
        await evidence(key)
        return [ledger.reviews[key]] if key in ledger.reviews else []

    app.include_router(router)

    @app.websocket("/v1/events")
    async def events(socket: WebSocket) -> None:
        if (
            socket.cookies.get("ring_demo") != session
            or socket.headers.get("origin") != "http://" + socket.headers["host"]
            or len(listeners) >= 16
        ):
            await socket.close(code=1008)
            return
        queue: asyncio.Queue[dict[str, str]] = asyncio.Queue(maxsize=32)

        async def forward() -> None:
            try:
                while True:
                    await socket.send_json(await queue.get())
            except WebSocketDisconnect:
                return

        listeners.add(queue)
        try:
            await socket.accept()
            async with asyncio.TaskGroup() as tasks:
                sender = tasks.create_task(forward())
                try:
                    if (await socket.receive())["type"] != "websocket.disconnect":
                        await socket.close(code=1008)
                finally:
                    sender.cancel()
        finally:
            listeners.discard(queue)
