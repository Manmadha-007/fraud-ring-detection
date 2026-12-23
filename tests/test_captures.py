import hashlib
import json
import os
import secrets
import unittest
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from ring_review.app import create_app
from ring_review.captures import PIXELS, Captures, Upload


def packet() -> dict[str, object]:
    return {
        "consent": True,
        "wrapped": b64encode(os.urandom(256)).decode(),
        "iv": b64encode(os.urandom(12)).decode(),
        "image": b64encode(os.urandom(PIXELS + 16)).decode(),
    }


class CaptureTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        directory = Path(folder.name)
        config = directory / "public.json"
        self.db = directory / "demo.sqlite"
        self.token = secrets.token_hex(32)
        config.write_text(
            json.dumps(
                {"public": "K" * 392, "digest": hashlib.sha256(self.token.encode()).hexdigest()}
            )
        )
        with patch.dict(
            os.environ,
            {
                "RING_CAPTURE_CONFIG": str(config),
                "RING_VIEW": "empty",
                "RING_MOCK_SCENARIO": "suspicious",
            },
        ):
            self.app = create_app(None, None, database=self.db)
        self.payer = self.enterContext(TestClient(self.app, base_url="http://localhost"))
        self.login(self.payer)
        self.item = self.payer.post(
            "/v1/payments",
            json={
                "request_id": "consent",
                "amount_paise": 30000,
                "sender": "a",
                "receiver": "b",
            },
        ).json()
        self.key = self.item["id"]
        self.upload = "/v1/captures?key=" + self.key
        self.view = "/v1/captures/" + self.key + "/view"
        self.confirm = "/v1/payments/" + self.key + "/verify"

    def login(self, c: TestClient) -> None:
        csrf = c.get("/v1/demo", headers={"x-demo": "local"}).json()["csrf"]
        c.headers.update({"origin": "http://localhost", "x-csrf-token": csrf})

    def test_authorization_and_audit(self) -> None:
        c = self.payer
        body = packet()
        self.assertEqual(c.post(self.upload, json={**body, "consent": False}).status_code, 422)
        self.assertEqual(c.post(self.upload, json={**body, "image": "bad"}).status_code, 422)
        self.assertEqual(
            c.post(self.upload, json=body, headers={"x-csrf-token": "bad"}).status_code, 403
        )
        other = TestClient(self.app, base_url="http://localhost")
        self.addCleanup(other.close)
        self.login(other)
        self.assertEqual(other.post(self.upload, json=body).status_code, 403)
        self.assertEqual(other.post(self.confirm, json={"approve": True}).status_code, 403)
        with c.websocket_connect("ws://localhost/v1/events?phases=1&snapshot=1") as ws:
            record = c.post(self.upload, json=body).json()
            self.assertEqual(
                ws.receive_json(),
                {"event": "verification", "status": "submitted", "id": self.key},
            )
        self.assertEqual(record["account_id"], "a")
        self.assertEqual(record["transaction_id"], self.key)
        self.assertEqual(record["outcome"], "awaiting_confirmation")
        self.assertEqual(c.post(self.upload, json=body).status_code, 409)
        self.assertEqual(c.get(self.view).status_code, 405)
        self.assertEqual(c.post(self.view, json={"token": "0" * 64}).status_code, 403)
        self.assertEqual(c.post(self.view, json={"token": self.token}).json(), body)
        state = c.get("/v1/workspace")
        self.assertNotIn(str(body["image"]), state.text)
        self.assertEqual(state.json()["balances"]["b"], 1000000)
        self.assertEqual(state.json()["payments"][0]["status"], "verification_required")
        approved = c.post(self.confirm, json={"approve": True}).json()
        self.assertEqual(approved["verification"]["outcome"], "approved")
        self.assertEqual(approved["status"], "settled")
        self.assertNotIn(str(body["image"]).encode(), self.db.read_bytes())
        self.assertEqual(
            c.post("/v1/scenarios/select", json={"name": "empty"}).status_code, 200
        )
        self.assertEqual(c.post(self.view, json={"token": self.token}).status_code, 410)

    def test_cancel_removes_capture(self) -> None:
        self.assertEqual(self.payer.post(self.upload, json=packet()).status_code, 200)
        response = self.payer.post("/v1/captures/" + self.key + "/remove", json={})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.payer.post(self.view, json={"token": self.token}).status_code, 410
        )
        self.assertEqual(
            self.payer.get("/v1/payments/" + self.key).json()["status"], "verification_required"
        )

    def test_no_photo(self) -> None:
        result = self.payer.post(self.confirm, json={"approve": True}).json()
        self.assertEqual(result["verification"]["capture_status"], "skipped")
        self.assertEqual(result["verification"]["outcome"], "approved")


class Expiry(unittest.IsolatedAsyncioTestCase):
    async def test_cleanup_without_reads(self) -> None:
        import asyncio

        vault = Captures(None)
        with patch("ring_review.captures.TTL", 0.01):
            vault.add("test", Upload.model_validate(packet()))
        await asyncio.sleep(0.05)
        self.assertFalse(vault.images)
        self.assertFalse(vault.timers)
