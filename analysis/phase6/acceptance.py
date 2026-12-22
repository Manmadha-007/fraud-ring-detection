"""Real API checks with disposable review persistence across server restarts."""

import hashlib
import json
import os
import secrets
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx

from ring_review import investigate as api
from tests.browser import local_server


def require(ok, msg):
    if not ok:
        raise AssertionError(msg)


def run():
    data = {"alerts": [], "case": [], "evaluation": [], "concurrent": [], "replay": []}
    key = secrets.token_hex(24)
    os.environ["RING_LOCAL_KEY"] = key
    with tempfile.TemporaryDirectory() as root:
        api.STORE = Path(root) / "test.db"
        with (
            local_server() as url,
            httpx.Client(
                base_url=url + "/v1/review/",
                headers={"x-ring": "local"},
                timeout=15,
                trust_env=False,
            ) as client,
        ):

            def create(i):
                body = dict(id=str(uuid4()), mode="replay", world=i)
                path = "runs/" + body["id"]
                r = client.post("runs", json=body)
                require(r.is_success, "start")
                for _ in range(150):
                    s = client.get(path).json()
                    if s["state"] != "running":
                        break
                    time.sleep(0.01)
                require(client.post("runs", json=body).json()["id"] == body["id"], "duplicate")
                return path, s

            for i in [1, 36, 40, 49, 66]:
                require(
                    client.post(
                        "runs", json=dict(id=str(uuid4()), world=i, mode="live")
                    ).status_code
                    == 422,
                    "scope",
                )
            require(
                client.post(
                    "runs",
                    json=dict(id=str(uuid4()), world=37, mode="live"),
                    headers={"origin": "https://invalid.example"},
                ).status_code
                == 403,
                "origin",
            )
            for i in [37, 38, 39] * 4:
                path, s = create(i)
                require(s["state"] == "complete", "replay")
                data["replay"].append(1000 * s["seconds"])
            a = path + "/alerts"
            z = client.get(a + "?limit=1").json()["items"][0]
            require(client.get(a + "?limit=1&offset=1").json()["items"][0]["rank"] == 2, "page")
            require(client.get(a + "?model=nope").status_code == 422, "model")
            require(client.get(a + "?threshold=1").json()["total"] == 0, "empty")
            require(
                client.get(path + "/evaluation?threshold=1").json()["precision"] is None,
                "empty metrics",
            )
            c = path + "/cases/" + z["id"]
            row = client.get(c).json()["case"]
            require("truth" not in str(row) and "episodes" not in str(row), "labels")
            scores = sorted((j["profile"] for j in row["accounts"].values()), reverse=True)
            require(abs(sum(scores[:2]) / 2 - z["score"]) < 1e-7, "graph contribution")
            body = dict(
                id=str(uuid4()),
                disposition="dismiss",
                reason="Reconcile invoice",
                model="profile",
                threshold=0,
            )
            h = {"authorization": "Bearer " + key}
            require(client.post(c + "/decisions", json=body).status_code == 403, "judge")
            require(client.post(c + "/decisions", json=body, headers=h).is_success, "save")
            require(
                client.post(c + "/decisions", json=body, headers=h).status_code == 409,
                "duplicate decision",
            )
            client.get(a + "?model=direct_logistic&threshold=0.4")

            def measure(endpoint):
                t = time.perf_counter()
                client.get(endpoint).raise_for_status()
                return (time.perf_counter() - t) * 1000

            for k, p in [("alerts", a), ("case", c), ("evaluation", path + "/evaluation")]:
                data[k] = [measure(p) for _ in range(25)]
            with ThreadPoolExecutor(4) as pool:
                data["concurrent"] = list(pool.map(measure, [c] * 24))
            with patch.object(
                api, "registry", return_value={"worlds": {"37": {"digest": "0" * 64}}}
            ):
                bad, status = create(37)
                require(
                    status["state"] == "failed"
                    and client.get(bad + "/alerts").status_code == 409,
                    "corrupt",
                )
            with closing(api.connect()) as db:
                try:
                    db.execute("update decisions set reason='replaced'")
                except api.sqlite3.IntegrityError:
                    pass
                else:
                    raise ValueError("mutable")
        with local_server() as url:
            original = httpx.get(
                url + "/v1/review/decisions/" + body["id"], trust_env=False
            ).json()["snapshot"]
            require(
                original["case"] == row and original["selection"]["score"] == z["score"],
                "restart",
            )
            data["snapshot_hash"] = hashlib.sha256(
                json.dumps(original, sort_keys=True).encode()
            ).hexdigest()
    (api.ROOT / "reports/phase6/runtime.json").write_text(json.dumps(data))
    print("API acceptance passed")


if __name__ == "__main__":
    run()
