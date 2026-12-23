import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from ring_review.app import create_app
from ring_review.model import Export, MockModelProvider

ORIGIN = "http://localhost"
BODY = {"request_id": "demo", "sender": "a", "receiver": "b", "amount_paise": 100}
URL = "/v1/payments"


class Payments(unittest.TestCase):
    def client(self, name: str = "normal") -> TestClient:
        with patch.dict(
            os.environ, {"RING_MOCK_SCENARIO": name, "RING_MODEL": "mock", "RING_VIEW": "empty"}
        ):
            client = TestClient(create_app(None, None), base_url=ORIGIN)
        self.addCleanup(client.close)
        return client

    def login(self, c: TestClient) -> None:
        csrf = c.get("/v1/demo", headers={"X-Demo": "local"}).json()["csrf"]
        c.headers.update({"origin": ORIGIN, "x-csrf-token": csrf})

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

    def test_demo_tunnel(self) -> None:
        site = "https://example.ngrok-free.dev"
        for invalid in ("*", site + "/", site + ".other", "http://example.ngrok-free.dev"):
            with self.assertRaises(ValueError):
                create_app(None, None, tunnel_origin=invalid)
        app = create_app(None, None, tunnel_origin=site)
        proxy = {
            "host": "127.0.0.1:8000",
            "x-forwarded-host": "example.ngrok-free.dev",
            "x-forwarded-proto": "https",
            "origin": site,
            "x-demo": "local",
        }
        with (
            TestClient(app, base_url=site, client=("127.0.0.1", 1234)) as payer,
            TestClient(app, base_url=site, client=("127.0.0.1", 1235)) as viewer,
        ):
            for client in (payer, viewer):
                client.headers.update(proxy)
                demo = client.get("/v1/demo")
                self.assertIn("Secure", demo.headers["set-cookie"])
                client.headers["x-csrf-token"] = demo.json()["csrf"]
            for bad in (
                {"origin": site + ".other"},
                {"origin": ORIGIN},
                {"x-forwarded-host": "other.ngrok-free.dev"},
                {"x-forwarded-proto": "http"},
                {"x-csrf-token": "wrong"},
            ):
                self.assertEqual(payer.post(URL, json=BODY, headers=bad).status_code, 403)
            ws = site.replace("https:", "wss:") + "/v1/events"
            with (
                self.assertRaises(WebSocketDisconnect),
                viewer.websocket_connect(ws, headers={"origin": ORIGIN}),
            ):
                pass
            with viewer.websocket_connect(ws) as socket:
                result = payer.post(URL, json=BODY)
                self.assertEqual(result.status_code, 200)
                self.assertEqual(socket.receive_json()["status"], result.json()["status"])
            payer.cookies.clear()
            self.assertEqual(payer.post(URL, json=BODY).status_code, 401)
        with TestClient(app, base_url=ORIGIN) as direct:
            self.assertEqual(direct.get("/v1/demo", headers=proxy).status_code, 403)
            self.login(direct)
            self.assertEqual(direct.get("/v1/workspace").status_code, 200)

    def test_demo_logout(self) -> None:
        c = self.client()
        self.login(c)
        self.assertEqual(c.get("/v1/workspace").status_code, 200)
        url = "/v1/demo/logout"
        self.assertEqual(c.post(url).status_code, 403)
        headers = {"x-demo": "local"}
        self.assertEqual(
            c.post(url, headers={**headers, "origin": "https://other.example"}).status_code, 403
        )
        self.assertEqual(c.post(url, headers=headers).status_code, 200)
        self.assertEqual(c.get("/v1/workspace").status_code, 401)

    def test_access(self) -> None:
        c = self.client()
        self.assertEqual(c.post(URL, json=BODY).status_code, 401)
        self.assertEqual(c.get("/v1/demo").status_code, 403)
        self.login(c)
        for headers in ({"origin": "https://other.example"}, {"x-csrf-token": "bad"}):
            self.assertEqual(c.post(URL, json=BODY, headers=headers).status_code, 403)
        with (
            self.assertRaises(WebSocketDisconnect),
            c.websocket_connect(
                "ws://localhost/v1/events", headers={"origin": "https://other.example"}
            ),
        ):
            self.fail("Origin accepted")
        for invalid in (
            {"amount_paise": True},
            {"amount_paise": 0},
            {"receiver": "z"},
            {"receiver": "a"},
            {"scenario": "critical"},
        ):
            self.assertEqual(c.post(URL, json={**BODY, **invalid}).status_code, 422)
        hosted = TestClient(
            create_app("review.onrender.com", "https://review.vercel.app"),
            base_url="https://review.onrender.com",
        )
        self.assertEqual(hosted.post(URL, json=BODY).status_code, 404)

    def test_settle_once(self) -> None:
        c = self.client()
        self.login(c)
        first = c.post(URL, json=BODY).json()
        self.assertEqual(first["assessment"]["model"]["provider"], "mock")
        self.assertEqual(first["status"], "settled")
        self.assertEqual(c.post(URL, json=BODY).json(), first)
        self.assertEqual(c.post(URL, json={**BODY, "receiver": "c"}).status_code, 409)
        self.assertEqual(len(c.get("/v1/ledger").json()["payments"]), 1)
        self.assertEqual(c.get("/v1/alerts").json(), [])

    def test_verification_and_socket(self) -> None:
        with self.client("suspicious") as c:
            self.login(c)
            with c.websocket_connect("ws://localhost/v1/events") as socket:
                item = c.post(URL, json=BODY).json()
                self.assertEqual(socket.receive_json()["status"], "verification_required")
                self.assertEqual(socket.receive_json()["event"], "alert")
                self.assertFalse(c.get("/v1/ledger").json()["payments"])
                path = f"{URL}/{item['id']}/verify"
                verified = c.post(path, json={"approve": True})
                self.assertEqual(verified.json()["status"], "settled")
                self.assertEqual(socket.receive_json()["status"], "settled")
                self.assertEqual(c.post(path, json={"approve": True}).status_code, 409)
                self.assertEqual(len(c.get("/v1/ledger").json()["payments"]), 1)

    def test_result_stream_tracks_persisted_revisions(self) -> None:
        c = self.client("suspicious")
        self.login(c)
        with c.websocket_connect(
            "ws://localhost/v1/events?phases=1&snapshot=1&results=1"
        ) as ws:
            attempt = c.post(URL, json=BODY).json()
            pending = ws.receive_json()
            self.assertEqual(json.loads(pending["attempt"])["status"], "pending")
            final = ws.receive_json()
            self.assertEqual(final["event"], "payment")
            self.assertEqual(json.loads(final["attempt"]), attempt)
            self.assertEqual(int(final["revision"]), int(pending["revision"]) + 1)
            self.assertEqual(int(final["revision"]), c.get("/v1/workspace").json()["revision"])
            confirmed = c.post(f"{URL}/{attempt['id']}/verify", json={"approve": True}).json()
            # No redundant assessment or alert refresh between the two decisions.
            update = ws.receive_json()
            self.assertEqual(update["status"], "settled")
            self.assertEqual(json.loads(update["attempt"]), confirmed)
            self.assertEqual(int(update["revision"]), int(final["revision"]) + 1)

    def test_hold_review(self) -> None:
        c = self.client("critical")
        self.login(c)
        item = c.post(URL, json=BODY).json()
        self.assertEqual(item["status"], "held")
        key = item["id"]
        self.assertEqual(c.get("/v1/alerts").json(), [key])
        self.assertEqual(c.post(f"{URL}/{key}/verify", json={"approve": True}).status_code, 409)
        path = f"/v1/alerts/{key}"
        decision = {"disposition": "dismiss", "reason": "expected_activity"}
        result = c.post(path + "/decisions", json=decision)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(c.get(path + "/history").json(), [result.json()])
        decision["disposition"] = "confirm"
        self.assertEqual(c.post(path + "/decisions", json=decision).status_code, 409)
        self.assertEqual(c.get(path + "/evidence").json(), item)
        self.assertFalse(c.get("/v1/ledger").json()["payments"])

    def test_inference_failure(self) -> None:
        c = self.client()
        self.login(c)
        with patch.object(MockModelProvider, "predict", side_effect=RuntimeError):
            failure = c.post(URL, json=BODY)
        self.assertEqual(failure.status_code, 503)
        self.assertEqual(c.get("/v1/model").json()["prediction"], "failed")
        self.assertFalse(c.get("/v1/ledger").json()["payments"])

    def test_adapter_uses_same_contract(self) -> None:
        with (
            TemporaryDirectory() as folder,
            patch.dict(
                os.environ,
                {"RING_BUNDLE": folder, "RING_VIEW": "empty", "RING_MODEL": "graphsage"},
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "artifacts"):
                create_app(None, None)
            (Path(folder) / "fixture").touch()
            loader = Mock(
                return_value=Export(
                    "fixture", "test-digest", lambda snap: {a.id: 0.1 for a in snap.accounts}
                )
            )
            with TestClient(create_app(None, None, loader=loader), base_url=ORIGIN) as c:
                self.login(c)
                result = c.post(URL, json=BODY).json()
                self.assertEqual(result["status"], "settled")
                self.assertEqual(result["assessment"]["model"]["version"], "fixture")
                self.assertEqual(c.get("/v1/model").json()["prediction"], "complete")
                loader.assert_called_once_with(Path(folder))
