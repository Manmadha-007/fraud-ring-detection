"""Serve the API on Render and the self-contained workspace on loopback."""

import os
import re
from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from starlette.datastructures import Headers
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send

from ring_review import hosted, investigate
from ring_review.adapter import load
from ring_review.api import attach
from ring_review.model import Loader
from ring_review.session import session

WEB = Path(__file__).with_name("web")
POLICY = (
    "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
    "form-action 'none'; font-src 'self'; style-src 'self'; script-src 'self'; "
    "connect-src 'self'"
)


class ResponsePolicy(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method == "POST":
            limit = (
                256000 if request.url.path in {"/v1/scenarios/upload", "/v1/captures"} else 4096
            )
            length = request.headers.get("content-length", "")
            if not length.isdecimal() or len(length) > 6 or int(length) > limit:
                return JSONResponse({"detail": f"Expected at most {limit} bytes"}, 413)
        response = await call_next(request)
        check = request.url.path == "/" and request.app.state.device_check
        camera = (
            "(self)"
            if request.url.path == "/" and (request.app.state.photos or check)
            else "()"
        )
        location = "(self)" if check else "()"
        response.headers.update(
            {
                "Content-Security-Policy": POLICY,
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Permissions-Policy": f"camera={camera}, microphone=(), geolocation={location}",
            }
        )
        return response


class Health(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    status: Literal["ok"]
    scope: Literal["synthetic"]


def allowed_hosts(hostname: str | None) -> list[str]:
    hosts = ["127.0.0.1", "localhost"]
    if hostname is not None:
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.onrender\.com", hostname):
            raise ValueError("Expected one Render service hostname")
        hosts.append(hostname)
    return hosts


class DemoTunnel:
    """Recognise one configured HTTPS tunnel from the loopback agent only."""

    def __init__(self, app: ASGIApp, origin: str):
        self.app = app
        self.origin = origin

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in {"http", "websocket"}:
            headers = Headers(scope=scope)
            hosts = headers.getlist("x-forwarded-host")
            protocols = headers.getlist("x-forwarded-proto")
            if hosts or protocols:
                peer = scope.get("client")
                if not (
                    peer
                    and peer[0] == "127.0.0.1"
                    and hosts == [self.origin.removeprefix("https://")]
                    and protocols == ["https"]
                ):
                    if scope["type"] == "websocket":
                        await send({"type": "websocket.close", "code": 1008})
                    else:
                        await JSONResponse({"detail": "Invalid tunnel"}, 403)(
                            scope, receive, send
                        )
                    return
                scope = dict(scope, demo_origin=self.origin)
        await self.app(scope, receive, send)


def configure_web_origin(application: FastAPI, origin: str | None) -> None:
    if not origin:
        raise ValueError("Set RING_WEB_ORIGIN for the hosted API")
    if not re.fullmatch(r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.vercel\.app", origin):
        raise ValueError("Expected one HTTPS Vercel origin")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[origin],
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "X-View"],
    )


def workspace() -> FileResponse:
    return FileResponse(WEB / "index.html")


def health() -> Health:
    """Report availability only. This says nothing about a detection run."""
    return Health(status="ok", scope="synthetic")


def create_app(
    hostname: str | None,
    origin: str | None,
    *,
    loader: Loader | None = None,
    database: Path | None = None,
    tunnel_origin: str | None = None,
) -> FastAPI:
    application = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    attach(application, hostname is not None, loader, database, origin)
    application.get("/v1/health")(health)
    if tunnel_origin is not None:
        if hostname is not None or not re.fullmatch(
            r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.ngrok-free\.dev", tunnel_origin
        ):
            raise ValueError("Expected one exact HTTPS ngrok-free.dev origin for local use")
        application.add_middleware(DemoTunnel, origin=tunnel_origin)
    if hostname is None:
        application.include_router(investigate.router)

        @application.get("/review")
        def fallback() -> FileResponse:
            return FileResponse(WEB / "review.html")

        application.mount("/assets", StaticFiles(directory=WEB), name="assets")
        application.get("/")(workspace)
    else:
        configure_web_origin(application, origin)
        if os.getenv("RING_STORAGE_PROOF"):
            application.include_router(hosted.router)
        application.get("/v1/session")(session)
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts(hostname))
    application.add_middleware(ResponsePolicy)
    return application


app = create_app(
    os.getenv("RENDER_EXTERNAL_HOSTNAME"),
    os.getenv("RING_WEB_ORIGIN"),
    loader=load if os.getenv("RING_MODEL") == "graphsage" else None,
    tunnel_origin=os.getenv("RING_TUNNEL_ORIGIN"),
    database=Path(os.getenv("RING_DB", ".local/fraudshield.sqlite3")),
)
