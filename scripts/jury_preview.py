"""Run the production jury flow against isolated loopback demo services."""

import os
import secrets
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ring_review.jury import JURY_SITE as SITE


def main() -> None:
    if os.getenv("RENDER_EXTERNAL_HOSTNAME"):
        raise RuntimeError("Use this preview only on loopback")
    for key in ("SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "RING_TUNNEL_ORIGIN"):
        os.environ.pop(key, None)
    os.environ.update(
        RING_STORAGE_PROOF=secrets.token_hex(32),
        RING_WEB_ORIGIN=SITE,
        RING_VIEW="empty",
        RING_DB=":memory:",
    )
    if "RING_BUNDLE" in os.environ or Path("models/graphsage").exists():
        os.environ.setdefault("RING_MODEL", "graphsage")

    from ring_review import hosted
    from ring_review.adapter import load
    from ring_review.api import attach
    from ring_review.app import WEB, ResponsePolicy, health
    from ring_review.replay import REPLAY_PATH
    from ring_review.session import session

    if not REPLAY_PATH.is_file():
        raise RuntimeError("Run npm run prepare:replay first")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    loader = load if os.getenv("RING_MODEL") == "graphsage" else None
    attach(app, True, loader, None, SITE, local_jury=True)
    app.include_router(hosted.router)
    app.get("/v1/health")(health)
    app.get("/v1/session")(session)
    app.mount("/assets", StaticFiles(directory=WEB))
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
    app.add_middleware(ResponsePolicy)

    @app.get("/")
    def preview() -> HTMLResponse:
        # Keep the SDK on loopback. Only the temporary jury entry is available.
        config = (
            f'<meta name="ring-api" content="{SITE}">'
            f'<meta name="ring-auth" content="{SITE}">'
            '<meta name="ring-key" content="sb_publishable_local_preview">'
        )
        page = (WEB / "index.html").read_text(encoding="utf8")
        return HTMLResponse(page.replace("<head>", "<head>" + config))

    uvicorn.run(app, host="127.0.0.1", port=8013, access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
