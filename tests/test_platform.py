import unittest
from functools import partial
from unittest.mock import patch

import httpx
from fastapi import FastAPI

from ring_review.app import app, configure_web_origin, create_app


class PlatformTests(unittest.IsolatedAsyncioTestCase):
    async def test_origin(self) -> None:
        site = "https://review.vercel.app"
        api = FastAPI()
        configure_web_origin(api, site)
        for origin in ("*", site + "/", site + ".example"):
            with self.assertRaises(ValueError):
                configure_web_origin(api, origin)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://localhost"
        ) as client:
            for origin, status in ((site, 200), ("https://other.vercel.app", 400)):
                response = await client.options(
                    "/v1/session",
                    headers={
                        "Origin": origin,
                        "Access-Control-Request-Method": "GET",
                        "Access-Control-Request-Headers": "authorization",
                    },
                )
                self.assertEqual(response.status_code, status)
                self.assertEqual(
                    response.headers.get("access-control-allow-origin"),
                    site if status == 200 else None,
                )

    async def test_deployment_boundaries(self) -> None:
        host = "review.onrender.com"
        site = "https://review.vercel.app"
        with self.assertRaises(ValueError):
            create_app(host, None)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as local:
            self.assertEqual((await local.get("/v1/session")).status_code, 404)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(host, site)),
            base_url="https://" + host,
        ) as hosted:
            for path in ("/", "/assets/status.js", "/data", "/.env"):
                self.assertEqual((await hosted.get(path)).status_code, 404)
            response = await hosted.get("/v1/health", headers={"Origin": site})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["access-control-allow-origin"], site)

    async def test_membership(self) -> None:
        env = {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
        }
        uid = "00000000-0000-4000-8000-000000000001"
        auth = {"Authorization": "Bearer synthetic"}
        path = "/v1/session"
        api = create_app("review.onrender.com", "https://review.vercel.app")
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="https://review.onrender.com"
        ) as client:
            with patch.dict("os.environ", {"SUPABASE_URL": ""}):
                self.assertEqual((await client.get(path)).status_code, 503)
            with patch.dict("os.environ", env):
                self.assertEqual((await client.get(path)).status_code, 401)
                transport = httpx.MockTransport

                def respond(code: int, rows: object, request: httpx.Request) -> httpx.Response:
                    self.assertEqual(request.headers["authorization"], auth["Authorization"])
                    self.assertEqual(request.headers["apikey"], env["SUPABASE_PUBLISHABLE_KEY"])
                    if request.url.path == "/auth/v1/user":
                        return httpx.Response(code, json={"id": uid})
                    self.assertEqual(request.url.path, "/rest/v1/investigators")
                    self.assertEqual(request.url.params["user_id"], "eq." + uid)
                    return httpx.Response(200, json=rows)

                factory = httpx.AsyncClient
                for code, rows, status, role in (
                    (401, [], 401, None),
                    (500, [], 503, None),
                    (200, [], 200, "judge"),
                    (200, [{"user_id": uid}], 200, "investigator"),
                    (200, [{"user_id": "other"}], 503, None),
                ):
                    handler = partial(respond, code, rows)
                    with patch(
                        "ring_review.session.httpx.AsyncClient",
                        side_effect=partial(factory, transport=transport(handler)),
                    ):
                        response = await client.get(path, headers=auth)
                        self.assertEqual(response.status_code, status)
                        if role:
                            self.assertEqual(response.json(), {"role": role})
