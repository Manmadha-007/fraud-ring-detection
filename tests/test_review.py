"""Boundary tests without model files, external services or development data."""

import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient

from ring_review import investigate as desk
from ring_review.app import app, create_app


class ReviewTest(unittest.IsolatedAsyncioTestCase):
    async def test_local_boundary(self) -> None:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://localhost"
        ) as client:
            self.assertEqual((await client.get("/review")).status_code, 200)
            route = "/v1/review/runs"
            data = {"id": str(uuid4()), "mode": "live", "world": 37}
            self.assertEqual((await client.post(route, json=data)).status_code, 403)
            client.headers["x-ring"] = "local"
            for w in (36, 40, 49, 60, 61, 66):
                self.assertEqual(
                    (await client.post(route, json=data | {"world": w})).status_code, 422
                )
            self.assertEqual((await client.post(route, content=b"x" * 4097)).status_code, 413)
            with (
                patch.object(
                    desk, "registry", return_value={"worlds": {"37": {"digest": "fake"}}}
                ),
                desk.gate,
            ):
                import tempfile
                from pathlib import Path

                with (
                    tempfile.TemporaryDirectory() as folder,
                    patch.object(desk, "STORE", Path(folder) / "store.db"),
                ):
                    self.assertEqual((await client.post(route, json=data)).status_code, 429)

    async def test_hosted_isolation(self) -> None:
        hosted = create_app("demo.onrender.com", "https://demo.vercel.app")
        async with AsyncClient(
            transport=ASGITransport(app=hosted), base_url="https://demo.onrender.com"
        ) as client:
            for path in ["/review", "/v1/review/catalog", "/v1/review/runs"]:
                self.assertEqual((await client.get(path)).status_code, 404)

    def test_empty_and_invalid(self) -> None:
        self.assertEqual(desk.queue({"queues": {"profile": []}}, "profile", 0), [])
        with self.assertRaises(HTTPException):
            desk.queue({"queues": {}}, "unknown", 0)
        with self.assertRaises(ValueError):
            desk.check(b"{}", "corrupt")
