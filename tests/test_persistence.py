import os
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from ring_review.adapter import FOLDS, VERSION
from ring_review.app import create_app
from ring_review.demo import scenario
from ring_review.metrics import Result, metrics, summarize
from ring_review.model import ModelInfo


class Persistence(unittest.TestCase):
    def setUp(self) -> None:
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "demo.sqlite"
        self.body = {"request_id": "first", "sender": "a", "receiver": "b", "amount_paise": 125}

    def client(self, role: str = "investigator") -> TestClient:
        with patch.dict(os.environ, {"RING_LOCAL_ROLE": role}):
            c = TestClient(
                create_app(None, None, database=self.db), base_url="http://localhost"
            )
        self.addCleanup(c.close)
        demo = c.get("/v1/demo", headers={"X-Demo": "local"}).json()
        c.headers.update({"Origin": "http://localhost", "X-CSRF-Token": demo["csrf"]})
        return c

    def test_restart(self) -> None:
        c = self.client()
        settings = {"mock": "suspicious", "policy": {"verify": 50, "hold": 86}}
        self.assertEqual(c.post("/v1/settings", json=settings).status_code, 200)
        first = c.post("/v1/payments", json=self.body).json()
        key = first["id"]
        c = self.client()
        self.assertEqual(c.post("/v1/payments", json=self.body).json(), first)
        self.assertEqual(c.get("/v1/graph").json()["edges"][0]["kind"], "verification_required")
        self.assertEqual(
            c.post(f"/v1/payments/{key}/verify", json={"approve": True}).status_code, 200
        )
        decision = {"disposition": "confirm", "reason": "ordered_transfers"}
        self.assertEqual(c.post(f"/v1/alerts/{key}/decisions", json=decision).status_code, 200)
        c = self.client()
        state = c.get("/v1/workspace").json()
        self.assertEqual(state["balances"]["a"], 999875)
        self.assertEqual(state["reviews"][key]["decision"], decision)
        self.assertEqual(len(state["payments"]), 1)
        self.assertEqual(
            c.get("/v1/graph/edges", params={"key": "event:" + key}).json()["kind"], "transfer"
        )
        self.assertEqual(c.get("/v1/metrics").json(), {"status": "pending"})

    def test_roles_and_upload(self) -> None:
        c = self.client("payment")
        for url in ("graph", "metrics", "alerts"):
            self.assertEqual(c.get("/v1/" + url).status_code, 403)
        path = "/v1/scenarios/upload?name=demo"
        view = scenario("empty").model_dump(mode="json")
        self.assertEqual(c.post(path, json=view).status_code, 403)
        c = self.client()
        self.assertEqual(c.post(path, json={**view, "truth": []}).status_code, 422)
        self.assertEqual(c.post(path, json=view).status_code, 200)
        self.assertEqual(c.post(path, json=view).status_code, 409)
        self.assertEqual(self.client().get("/v1/workspace").json()["active"], "demo")
        self.assertEqual(
            c.post("/v1/payments", json=self.body, headers={"x-view": "empty"}).status_code, 409
        )

    @patch.dict(os.environ, {"RING_EVALUATION": ""})
    def test_aggregate_validation(self) -> None:
        info = ModelInfo(
            provider="graphsage",
            version=VERSION,
            artifact_digest=sha256("".join(FOLDS).encode()).hexdigest(),
        )
        self.assertEqual(
            metrics(info.model_copy(update={"artifact_digest": "other"}), 50),
            {"status": "pending"},
        )
        self.assertEqual(
            metrics(info.model_copy(update={"version": "other"}), 50), {"status": "pending"}
        )
        table = metrics(info, 50)
        self.assertEqual(table["accounts"], 11116)
        self.assertEqual(table["positives"], 212)
        self.assertEqual(table["selected"], {"model": 1451, "baseline": 0})
        self.assertAlmostEqual(table["model"]["precision"], 192 / 1451)
        self.assertAlmostEqual(table["model"]["recall"], 192 / 212)
        self.assertAlmostEqual(table["model"]["f1"], 384 / (212 + 1451))
        self.assertIsNone(table["baseline"]["precision"])
        self.assertEqual(metrics(info, 0)["model"]["recall"], 1)
        self.assertEqual(metrics(info, 100)["model"]["recall"], 0)
        self.assertEqual(metrics(info, 10)["baseline"]["recall"], 132 / 212)
        for key in ("model", "baseline"):
            counts = [metrics(info, t)["selected"][key] for t in range(101)]
            self.assertEqual(counts, sorted(counts, reverse=True))

    def test_cutoff(self) -> None:
        rows = [
            Result(positive=True, score=0.5, baseline=0.2),
            Result(positive=False, score=0.6, baseline=0.1),
        ]
        self.assertEqual(summarize(rows, 50, False), dict(precision=0.5, recall=1.0, f1=2 / 3))
        self.assertIsNone(summarize(rows, 50, True)["precision"])
