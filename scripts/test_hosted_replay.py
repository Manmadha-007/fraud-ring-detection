"""Exercise the source checkout's replay generator against the hosted API."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from ring_review.app import create_app


class HostedReplay(unittest.TestCase):
    def test_hosted_historical_replay(self) -> None:
        from scripts.prepare_replay import main as prepare

        site = "https://demo.vercel.app"
        endpoint = "/v1/scenarios/replay"
        stored: tuple[int, str] | None = None

        async def remote(
            auth: str, revision: int = 0, payload: str | None = None, admin: bool = False
        ) -> tuple[int, str] | None:
            nonlocal stored
            if payload is not None:
                self.assertTrue(admin)
                stored = (revision + 1, payload)
            return stored

        actor = Mock(role="investigator")
        with (
            TemporaryDirectory() as folder,
            patch.dict(
                os.environ, RING_STORAGE_PROOF="x" * 32, RING_MODEL="mock", RING_VIEW="empty"
            ),
            patch("ring_review.api.identity", return_value=("demo", actor)),
            patch("ring_review.api.Store.remote", side_effect=remote),
            patch("ring_review.api.REPLAY_PATH", Path(folder) / "view.json") as path,
            patch("scripts.prepare_replay.REPLAY_PATH", path),
            TestClient(
                create_app("demo.onrender.com", site), base_url="https://demo.onrender.com"
            ) as client,
        ):
            client.headers.update({"origin": site})
            self.assertFalse(client.get("/v1/workspace").json()["can_replay"])
            self.assertEqual(client.post(endpoint, json={}).status_code, 404)
            prepare()
            actor.role = "viewer"
            self.assertFalse(client.get("/v1/workspace").json()["can_replay"])
            self.assertEqual(client.post(endpoint, json={}).status_code, 403)
            actor.role = "investigator"
            self.assertTrue(client.get("/v1/workspace").json()["can_replay"])
            self.assertEqual(
                client.post(
                    endpoint, json={}, headers={"origin": "https://other.vercel.app"}
                ).status_code,
                403,
            )
            self.assertEqual(client.post(endpoint, json={}).status_code, 200)
            state = client.get("/v1/workspace").json()
            self.assertIn("empty", state["choices"])
            self.assertEqual(state["payments"], [])
            self.assertNotEqual(state["replay"]["payer"], state["replay"]["recipient"])
            self.assertEqual(client.post(endpoint, json={}).status_code, 200)
            next_state = client.get("/v1/workspace").json()
            self.assertIn(state["active"], next_state["choices"])
            self.assertNotEqual(next_state["replay"]["payer"], state["replay"]["payer"])
