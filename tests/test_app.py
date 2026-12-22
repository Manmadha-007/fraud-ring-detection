import unittest

from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from ring_review.app import Health, allowed_hosts, app


class WorkspaceTest(unittest.IsolatedAsyncioTestCase):
    def test_render_host_is_explicit(self) -> None:
        local = ["127.0.0.1", "localhost"]
        self.assertEqual(allowed_hosts(None), local)
        service = "fraud-ring-review.onrender.com"
        self.assertEqual(allowed_hosts(service), [*local, service])
        for invalid in ("", "*", "*.onrender.com", service + ".example", "https://" + service):
            with self.assertRaises(ValueError):
                allowed_hosts(invalid)

    async def asyncSetUp(self) -> None:
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://127.0.0.1")
        self.addAsyncCleanup(self.client.aclose)

    async def test_minimal_contract(self) -> None:
        response = await self.client.get("/v1/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "scope": "synthetic"})
        with self.assertRaises(ValidationError):
            Health.model_validate({"status": "ok", "scope": "real"})
        with self.assertRaises(ValidationError):
            Health.model_validate({"status": "ok", "scope": "synthetic", "rows": []})

    async def test_foreign_host_blocked(self) -> None:
        for path in ("/", "/v1/health", "/assets/status.js"):
            result = await self.client.get(path, headers={"host": "other.example"})
            self.assertEqual(result.status_code, 400)

    async def test_only_packaged_assets_and_read_routes(self) -> None:
        self.assertEqual((await self.client.get("/")).status_code, 200)
        for asset in ("status.js", "tokens.css", "workspace.css"):
            response = await self.client.get("/assets/" + asset)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.content)
        for path in ("/.env", "/docs", "/openapi.json", "/assets/%2e%2e/app.py", "/v1/runs"):
            self.assertEqual((await self.client.get(path)).status_code, 404)
        self.assertEqual((await self.client.post("/v1/health")).status_code, 405)

    async def test_policy_on_success_and_failure(self) -> None:
        for path in ("/", "/v1/health", "/missing"):
            response = await self.client.get(path, headers={"Origin": "https://other.example"})
            headers = response.headers
            self.assertNotIn("access-control-allow-origin", headers)
            self.assertEqual(headers["cache-control"], "no-store")
            self.assertEqual(headers["x-content-type-options"], "nosniff")
            self.assertEqual(headers["referrer-policy"], "no-referrer")
            self.assertIn("frame-ancestors 'none'", headers["content-security-policy"])
            self.assertIn("connect-src 'self'", headers["content-security-policy"])
