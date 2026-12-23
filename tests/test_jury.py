import os
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from ring_review.app import create_app

SITE = "https://review.vercel.app"
HOST = "review.onrender.com"


class JuryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.enterContext(
            patch.dict(
                os.environ, RING_STORAGE_PROOF="x" * 32, RING_WEB_ORIGIN=SITE, RING_VIEW="empty"
            )
        )
        self.app = create_app(HOST, SITE)
        self.client = self.enterContext(TestClient(self.app, base_url="https://" + HOST))
        self.client.headers.update({"origin": SITE})

    def start(self) -> str:
        return "Bearer " + str(self.client.post("/v1/jury", json={}).json()["token"])

    def test_isolation(self) -> None:
        c = self.client
        self.assertEqual(
            c.post(
                "/v1/jury", json={}, headers={"origin": "https://other.vercel.app"}
            ).status_code,
            403,
        )
        first, second = self.start(), self.start()
        c.headers["authorization"] = first
        self.assertEqual(c.get("/v1/graph").status_code, 200)
        with c.websocket_connect(f"wss://{HOST}/v1/events", headers={"origin": SITE}) as ws:
            ws.send_text(first)
            body = dict(request_id="jury", sender="a", receiver="b", amount_paise=125)
            self.assertEqual(c.post("/v1/payments", json=body).status_code, 200)
            self.assertEqual(ws.receive_json()["event"], "payment")
        self.assertEqual(len(c.get("/v1/workspace").json()["payments"]), 1)
        c.headers["authorization"] = second
        self.assertEqual(c.get("/v1/workspace").json()["payments"], [])
        self.assertEqual(c.post("/v1/jury/logout", json={}).status_code, 200)
        self.assertEqual(c.get("/v1/graph").status_code, 401)
        c.headers["authorization"] = first
        self.app.state.jury.sessions[first].expires = 0
        self.assertEqual(c.get("/v1/workspace").status_code, 401)
        self.assertEqual(c.get("/v1/review/catalog").status_code, 401)

    def test_queue(self) -> None:
        c = self.client
        c.headers["authorization"] = self.start()
        import json
        from hashlib import sha256
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from ring_review import investigate as lab

        folder = Path(self.enterContext(TemporaryDirectory()))
        fixture = dict(
            world=38,
            cutoff="fixture",
            active=1,
            payments=1,
            associations=0,
            version="test",
            schema=1,
            queues=dict(profile=[], hub_profile=[]),
        )
        payload = json.dumps(fixture).encode()
        (folder / "38.json").write_bytes(payload)
        self.enterContext(patch.object(lab, "DATA", folder))
        self.enterContext(
            patch.object(
                lab,
                "registry",
                return_value={"worlds": {"38": {"digest": sha256(payload).hexdigest()}}},
            )
        )
        self.enterContext(patch.object(lab, "queue", return_value=[{"id": "case"}]))
        self.enterContext(patch.object(lab, "find", return_value={"id": "case"}))
        root = "/v1/review/runs"
        job = dict(id=str(uuid4()), mode="replay", world=38)
        rid = c.post(root, json=job).json()["id"]
        path = root + "/" + rid
        cid = c.get(path + "/alerts").json()["items"][0]["id"]
        decision = dict(
            id=str(uuid4()),
            reason="Jury review",
            model="profile",
            threshold=0,
            disposition="inconclusive",
        )
        self.assertEqual(
            c.post(path + "/cases/" + cid + "/decisions", json=decision).status_code, 200
        )
        record = "/v1/review/decisions/" + str(decision["id"])
        self.assertEqual(c.get(record).json()["reason"], "Jury review")
        c.headers["authorization"] = self.start()
        self.assertEqual(c.get(record).status_code, 404)
        self.assertEqual(c.get(path + "/alerts").status_code, 404)
