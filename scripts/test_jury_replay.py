"""End-to-end API checks for the opt-in synthetic jury preview."""

import hashlib
import json
import os
import secrets
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ring_review.api import attach
from ring_review.jury import JURY_SITE as SITE
from scripts.prepare_replay import main as prepare
from tests.test_captures import packet


class JuryReplay(unittest.TestCase):
    def test_jury_payment_isolation(self) -> None:
        folder = Path(self.enterContext(TemporaryDirectory()))
        source = folder / "source.json"
        config = folder / "public.json"
        token = secrets.token_hex(32)
        config.write_text(
            json.dumps(
                {"public": "x" * 392, "digest": hashlib.sha256(token.encode()).hexdigest()}
            )
        )
        self.enterContext(patch("scripts.prepare_replay.REPLAY_PATH", source))
        self.enterContext(patch("ring_review.api.REPLAY_PATH", source))
        self.enterContext(
            patch.dict(
                os.environ,
                RING_CAPTURE_CONFIG=str(config),
                RING_STORAGE_PROOF="x" * 32,
                RING_MODEL="mock",
                RING_VIEW="empty",
                RING_MOCK_SCENARIO="normal",
            )
        )
        prepare()
        app = FastAPI()
        attach(app, True, None, None, SITE, local_jury=True)
        c = self.enterContext(TestClient(app, base_url=SITE))
        c.headers.update({"origin": SITE})

        def login() -> str:
            token_value = c.post("/v1/jury", json={}).json()["token"]
            self.assertIsInstance(token_value, str)
            auth = f"Bearer {token_value}"
            c.headers["authorization"] = auth
            return auth

        first = login()
        state = c.get("/v1/workspace").json()
        replay = state["replay"]
        self.assertTrue(state["can_replay"])
        self.assertEqual(len(state["balances"]), 12)
        result = c.post(
            "/v1/payments",
            json=dict(
                request_id="test",
                sender=replay["payer"],
                receiver=replay["recipient"],
                amount_paise=30000,
            ),
        ).json()
        self.assertEqual(result["status"], "verification_required")
        key = result["id"]
        with TestClient(
            app, base_url=SITE, headers={"origin": SITE, "authorization": first}
        ) as other:
            self.assertEqual(
                other.post("/v1/captures?key=" + key, json=packet()).status_code, 403
            )
        self.assertEqual(c.post("/v1/captures?key=" + key, json=packet()).status_code, 200)
        after = c.get("/v1/workspace").json()
        self.assertEqual(after["payments"][0]["status"], "verification_required")
        self.assertEqual(after["balances"], state["balances"])
        first_images = app.state.jury.sessions[first].photos.images
        login()
        independent = c.get("/v1/workspace").json()
        self.assertNotEqual(independent["replay"]["payer"], replay["payer"])
        self.assertEqual(independent["available_captures"], [])
        self.assertEqual(c.post("/v1/scenarios/replay", json={}).status_code, 200)
        self.assertIn(key, first_images)
        c.headers["authorization"] = first
        self.assertEqual(c.post("/v1/jury/logout", json={}).status_code, 200)
        self.assertFalse(first_images)
        self.assertEqual(c.get("/v1/workspace").status_code, 401)
