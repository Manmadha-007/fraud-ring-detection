"""Serve only the packaged workspace and a minimal liveness contract."""

from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import Response

WEB = Path(__file__).with_name("web")
POLICY = (
    "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
    "form-action 'none'; style-src 'self'; script-src 'self'; connect-src 'self'"
)


class ResponsePolicy(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        response.headers.update(
            {
                "Content-Security-Policy": POLICY,
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            }
        )
        return response


class Health(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    status: Literal["ok"]
    scope: Literal["synthetic"]


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
app.add_middleware(ResponsePolicy)
app.mount("/assets", StaticFiles(directory=WEB), name="assets")


@app.get("/")
def workspace() -> FileResponse:
    return FileResponse(WEB / "index.html")


@app.get("/v1/health")
def health() -> Health:
    """Report availability only. This says nothing about a detection run."""
    return Health(status="ok", scope="synthetic")
