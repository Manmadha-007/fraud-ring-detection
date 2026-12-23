"""No outbound traffic. Real hosted router and SDK, isolated HTTP fixtures."""

import json
import os
import secrets
import time
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient
from playwright.sync_api import expect, sync_playwright

from analysis.phase7.parity import check
from ring_review.adapter import load
from ring_review.app import create_app

SITE = "https://test-ui.vercel.app"
API = "https://test-service.onrender.com"
AUTH = "https://fixture.supabase.co"
OUT = Path("reports/phase7")


def run():
    os.environ.update(
        SUPABASE_URL=AUTH,
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_fixture",
        RING_STORAGE_PROOF=secrets.token_hex(32),
        RING_WEB_ORIGIN=SITE,
    )
    people = {k: str(uuid4()) for k in ("judge", "investigator")}
    expired = set()
    saved = []

    def mock(req):
        role = req.headers["authorization"].split()[-1]
        uid = people[role]
        if req.url.path == "/auth/v1/user":
            return httpx.Response(401 if role in expired else 200, json=dict(id=uid))
        if req.url.path == "/rest/v1/investigators":
            return httpx.Response(200, json=[] if role == "judge" else [dict(user_id=uid)])
        check(req.headers["x-ring-proof"] == os.environ["RING_STORAGE_PROOF"], "proof")
        check(req.url.path == "/rest/v1/review_decisions", "path")
        if req.method == "POST":
            saved.append(dict(**json.loads(req.content), actor=uid, created="fixture"))
            return httpx.Response(201)
        return httpx.Response(200, json=[d for d in saved if d["actor"] == uid])

    client = httpx.AsyncClient

    def stub(**kw):
        return client(transport=httpx.MockTransport(mock), **kw)

    with (
        patch("httpx.AsyncClient", stub),
        TestClient(
            create_app("test-service.onrender.com", SITE, loader=load), base_url=API
        ) as app,
    ):
        base = "/v1/review"

        def headers(role):
            return {"authorization": "Bearer " + role, "origin": SITE}

        check(app.get(base + "/catalog").status_code == 401, "anonymous")
        paths = []
        for role in people:
            h = headers(role)

            def start(mode, h=h):
                return app.post(
                    base + "/runs", json=dict(id=str(uuid4()), world=38, mode=mode), headers=h
                )

            check(start("live").status_code == 422, "live")
            path = base + "/runs/" + start("replay").json()["id"]
            paths.append(path)
            item = app.get(path + "/alerts", headers=h).json()["items"][0]
            res = app.post(
                path + "/cases/" + item["id"] + "/decisions",
                headers=h,
                json=dict(
                    id=str(uuid4()),
                    reason="Fixture decision",
                    model="profile",
                    threshold=0,
                    disposition="inconclusive",
                ),
            )
            check(res.status_code == (403 if role == "judge" else 200), "role")
        check(len(saved) == 1, "write")
        check(
            app.get(paths[1] + "/alerts", headers=headers("judge")).status_code == 404,
            "cross owner",
        )
        check(
            app.get(base + "/decisions/" + saved[0]["id"], headers=headers("judge")).status_code
            == 404,
            "cross record",
        )
        check(
            app.get(
                base + "/decisions/" + saved[0]["id"], headers=headers("investigator")
            ).status_code
            == 200,
            "restore",
        )
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.environ["RING_BROWSER_PATH"])
            page = b.new_context().new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.set_default_timeout(9500)

            def serve(route):
                req = route.request
                u = req.url
                cors = {
                    "access-control-allow-origin": SITE,
                    "access-control-allow-headers": "*",
                    "access-control-allow-methods": "GET,POST",
                }
                if u.startswith(SITE + "/"):
                    name = u[len(SITE) + 1 :] or "index.html"
                    p = Path("web-dist") / name
                    if p.is_file():
                        route.fulfill(path=p)
                    else:
                        route.abort()
                elif req.method == "OPTIONS":
                    route.fulfill(headers=cors, status=204)
                elif u.startswith(AUTH + "/auth/v1/token"):
                    role = json.loads(req.post_data)["email"].split("@")[0]
                    route.fulfill(
                        headers=cors,
                        json=dict(
                            access_token=role,
                            refresh_token=secrets.token_hex(20),
                            expires_in=3600,
                            expires_at=int(time.time()) + 3600,
                            token_type="bearer",  # noqa: S106 - OAuth scheme
                            user=dict(
                                id=people[role],
                                aud="authenticated",
                                email=role + "@example.invalid",
                            ),
                        ),
                    )
                elif u.startswith(AUTH + "/auth/v1/logout"):
                    route.fulfill(status=204, headers=cors)
                elif u.startswith(AUTH + "/auth/v1/user"):
                    route.fulfill(headers=cors, json=dict(id=people["judge"]))
                elif u.startswith(API + "/"):
                    r = app.request(
                        req.method,
                        u,
                        headers={
                            "origin": SITE,
                            "authorization": req.headers.get("authorization", ""),
                            "content-type": "application/json",
                        },
                        content=req.post_data,
                    )
                    route.fulfill(
                        status=r.status_code,
                        headers=cors,
                        content_type="application/json",
                        body=r.content,
                    )
                else:
                    route.abort()

            page.route("**/*", serve)
            page.goto(SITE + "/#/cases")
            for width, height in [(1366, 768), (390, 844)]:
                page.set_viewport_size(dict(width=width, height=height))
                entry = page.get_by_role("button", name="Continue as jury")
                expect(entry).to_be_in_viewport()
                page.screenshot(path=OUT / f"jury-{width}.png")
                entry.click()
                page.get_by_role("button", name="Investigation", exact=True).click()
                page.get_by_role("link", name="Ring queue", exact=True).click()
                expect(page.locator(".workSession")).to_contain_text("Jury demo")
                page.reload()
                page.get_by_role("button", name="Run detection").click()
                page.locator(".cases tbody button").first.click()
                page.wait_for_selector(".caseNet")
                page.get_by_role("button", name="Sign out").click()
                expect(entry).to_be_enabled()
                page.reload()
                expect(entry).to_be_visible()
            page.set_viewport_size(dict(width=1366, height=768))
            page.screenshot(path=OUT / "login.png")
            for role in people:
                page.get_by_label("Email").fill(role + "@example.invalid")
                page.get_by_label("Password").fill(secrets.token_hex(12))
                page.get_by_role("button", name="Sign in", exact=True).click()
                expect(page.locator(".workSession")).to_contain_text(role)
                page.reload()
                page.get_by_role("button", name="Run detection").click()
                page.locator(".cases tbody button").first.click()
                page.wait_for_selector(".caseNet")
                check(
                    page.get_by_role("button", name="Record decision").count()
                    == int(role == "investigator"),
                    "UI permission",
                )
                if role == "judge":
                    other = page.context.new_page()
                    other.route("**/*", serve)
                    other.goto(SITE + "/#/cases")
                    other.get_by_label("Email").fill("investigator@example.invalid")
                    other.get_by_label("Password").fill(secrets.token_hex(12))
                    other.get_by_role("button", name="Sign in", exact=True).click()
                    expect(other.locator(".workSession")).to_contain_text("investigator")
                    expect(page.locator(".workSession")).to_contain_text("judge")
                    page.get_by_role("button", name="Sign out").click()
                    expect(page.get_by_label("Email")).to_be_visible()
                    expect(other.locator(".workSession")).to_contain_text("investigator")
                    page.reload()
                    expect(page.get_by_label("Email")).to_be_visible()
                    other.reload()
                    expect(other.locator(".workSession")).to_contain_text("investigator")
                    other.close()
                else:
                    expired.add(role)
                    page.reload()
                    expect(page.get_by_label("Email")).to_be_visible()
            check(not errors, str(errors))
            b.close()
    (OUT / "auth.json").write_text(
        json.dumps(
            dict(
                transport="Local fixtures only",
                judge="denied",
                investigator="allowed",
                anonymous=401,
                cross_owner=404,
                expired=401,
                session_reload=True,
                logout=True,
            )
        )
    )
    print("Hosted contract and login rehearsal passed")


if __name__ == "__main__":
    run()
