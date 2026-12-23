"""Exercise a real local server in Chromium. No service or external network is required."""

import asyncio
import os
import socket
import time
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from threading import Thread

import uvicorn
from fastapi import FastAPI
from playwright.sync_api import Browser, Page, Request, Route, expect, sync_playwright

from ring_review.app import app, create_app


@contextmanager
def local_server(application: FastAPI = app) -> Iterator[str]:
    config = uvicorn.Config(application, log_level="error", access_log=False)
    server = uvicorn.Server(config)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))

        # The Windows proactor can lose connection_lost on a browser TCP reset.
        # Scope the selector loop to the test server. Playwright needs subprocess support.
        def serve() -> None:
            asyncio.run(
                server.serve(sockets=[listener]), loop_factory=asyncio.SelectorEventLoop
            )

        worker = Thread(target=serve, daemon=True)
        worker.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not worker.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("Could not start the browser test server")
                time.sleep(0.02)
            yield f"http://127.0.0.1:{listener.getsockname()[1]}"
        finally:
            # Finish the browser's closing handshake before Uvicorn sends a second close.
            deadline = time.monotonic() + 2
            while server.server_state.connections and time.monotonic() < deadline:
                time.sleep(0.02)
            server.should_exit = True
            worker.join(timeout=5)
            if worker.is_alive():
                raise RuntimeError("Browser test server did not stop")


class BrowserCheck(unittest.TestCase):
    def exercise(self, page: Page, base: str) -> None:
        errors: list[str] = []
        external: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def record_request(request: Request) -> None:
            if not request.url.startswith(base + "/"):
                external.append(request.url)

        page.on("request", record_request)
        page.goto(base + "/#/status")
        expect(page.locator(".launch")).to_be_visible()
        page.get_by_role("link", name="Replay a synthetic ring with Threadturn").click()
        expect(page.locator(".launch")).to_be_hidden()
        expect(page.get_by_role("heading", name="Follow the money.")).to_be_visible()
        expect(page.locator(".sequence, .earth, .world")).to_have_count(0)
        expect(page.locator("#play")).to_have_count(0)
        expect(page.locator(".edition")).not_to_contain_text("038")
        expect(page.locator(".route [data-complete]:visible")).to_have_count(5)
        page.get_by_role("button", name="Trace ₹740 from A62A").click()
        expect(page.locator(".thread strong")).to_have_text("₹740")
        if page.viewport_size and page.viewport_size["width"] == 1440:
            page.emulate_media(reduced_motion="no-preference")
            completed = page.locator('.route [data-complete="true"]')
            for count in range(1, 6):
                expect(completed).to_have_count(count)
            expect(page.locator(".thread strong")).to_have_text("₹740")
            expect(page.locator(".thread strong")).to_have_text("₹663")
            expect(completed).to_have_count(5)
            page.emulate_media(reduced_motion="reduce")
        page.get_by_role("button", name="Open menu").click()
        expect(page.get_by_role("dialog")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.get_by_role("dialog")).not_to_be_visible()
        page.get_by_role("button", name="Check earlier activity").click()
        expect(page.locator(".finding")).to_contain_text("Two earlier days")
        page.get_by_role("button", name="The loop", exact=True).click()
        expect(page.locator(".finding")).to_contain_text("₹267 back")
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.get_by_role("link", name="Service status").click()
        expect(page.get_by_role("heading", name="Case review")).to_be_visible()
        expect(page.get_by_role("status")).to_contain_text("Connected")
        expect(page.get_by_role("status")).to_contain_text("No investigation is open")
        expect(page.get_by_text("Illustration", exact=True)).to_be_visible()
        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Payment User")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Fraud Investigator")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.get_by_role("button", name="Check again")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.locator("summary")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.get_by_role("row")).to_have_count(5)
        expect(page.get_by_role("table")).to_contain_text("09:29")
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

        labels = page.locator(".trace text")
        expect(labels).to_have_count(9)
        for label in labels.all():
            size = label.evaluate(
                "(el) => parseFloat(getComputedStyle(el).fontSize) * el.getScreenCTM().a"
            )
            self.assertGreaterEqual(size, 12, label.text_content())

        review = Path("test-results")
        review.mkdir(exist_ok=True)
        width = page.evaluate("innerWidth")
        page.screenshot(path=review / f"workspace-{width}.png", full_page=True)

        waiting: list[Route] = []
        retry = page.get_by_role("button", name="Check again")

        def hold_health(route: Route) -> None:
            waiting.append(route)

        page.route("**/v1/health", hold_health)
        with page.expect_request("**/v1/health"):
            retry.click()
        expect(retry).to_be_disabled()
        expect(page.get_by_role("status")).to_contain_text("Checking connection")
        self.assertEqual(len(waiting), 1)
        waiting[0].continue_()
        expect(retry).to_be_enabled()
        page.unroute("**/v1/health")

        def unavailable(route: Route) -> None:
            route.fulfill(status=503, body="internal detail")

        page.route("**/v1/health", unavailable)
        retry.click()
        expect(page.get_by_role("status")).to_contain_text("Connection unavailable")
        expect(page.locator("body")).not_to_contain_text("internal detail")
        expect(page.get_by_role("table")).to_be_visible()
        page.unroute("**/v1/health", unavailable)
        retry = page.get_by_role("button", name="Retry connection")
        page.route("**/v1/health", lambda route: route.fulfill(json={"scope": "real"}))
        with page.expect_response("**/v1/health"):
            retry.click()
        expect(retry).to_be_enabled()
        expect(page.get_by_role("status")).to_contain_text("Connection unavailable")
        page.unroute("**/v1/health")
        retry.click()
        expect(page.get_by_role("status")).to_contain_text("Connected")
        self.assertEqual(external, [])
        self.assertEqual(errors, [])

    def run_size(self, browser: Browser, base: str, width: int, height: int) -> None:
        page = browser.new_page(
            viewport={"width": width, "height": height}, reduced_motion="reduce"
        )
        try:
            self.exercise(page, base)
        finally:
            page.close()

    def test_sign_out_across_routes(self) -> None:
        with local_server() as base, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))

            def serve(route: Route) -> None:
                request = route.request
                if request.resource_type == "document":
                    response = route.fetch()
                    tags = (
                        f'<meta name="ring-api" content="{base}">'
                        '<meta name="ring-key" content="demo">'
                        f'<meta name="ring-auth" content="{base}">'
                    )
                    route.fulfill(
                        response=response,
                        body=response.text().replace("<head>", "<head>" + tags),
                    )
                elif "/auth/v1/token" in request.url:
                    route.fulfill(
                        json={
                            "access_token": "mock-session",
                            "refresh_token": "mock-refresh",
                            "expires_in": 3600,
                            "expires_at": int(time.time()) + 3600,
                            "token_type": "bearer",
                            "user": {"id": "mock-user", "role": "authenticated"},
                        }
                    )
                elif "/auth/v1/logout" in request.url:
                    route.fulfill(status=204)
                elif "/v1/session" in request.url:
                    route.fulfill(json={"role": "judge"})
                elif "/v1/workspace" in request.url:
                    route.fulfill(
                        json={
                            "admin": False,
                            "active": "demo",
                            "model": {"provider": "mock", "version": "demo"},
                            "balances": {"a": 10000, "b": 10000},
                            "payments": [],
                        }
                    )
                else:
                    route.continue_()

            try:
                for width in (1366, 320):
                    page = browser.new_page(
                        viewport={"width": width, "height": 820}, reduced_motion="reduce"
                    )
                    page.route("**/*", serve)
                    page.goto(base + "/#/cases")
                    exit_button = page.get_by_role("button", name="Sign out", exact=True)
                    for destination in ("menu", "status", "workspace", "recovery", "home"):
                        expect(exit_button).to_have_count(0)
                        page.get_by_label("Email", exact=True).fill("demo@example.test")
                        page.get_by_label("Password", exact=True).fill("synthetic-only")
                        page.get_by_role("button", name="Sign in", exact=True).click()
                        expect(page.locator(".workHeader")).to_be_visible()
                        if destination == "menu":
                            for path in (
                                "pay",
                                "investigate",
                                "evaluation",
                                "benchmark",
                                "cases",
                            ):
                                page.locator(f'.workHeader a[href="#/{path}"]').click()
                                expect(exit_button).to_be_in_viewport()
                            page.get_by_role("link", name="Threadturn home").click()
                            expect(exit_button).to_be_in_viewport()
                            page.get_by_role("button", name="Open menu").click()
                            expect(page.get_by_role("dialog")).to_be_visible()
                        elif destination == "status":
                            page.goto(base + "/#/status")
                        elif destination == "recovery":
                            page.goto(base + "/?recovery=1")
                            expect(
                                page.get_by_role("heading", name="Update password")
                            ).to_be_visible()
                        elif destination == "home":
                            page.goto(base + "/")
                        action = (
                            page.get_by_role("dialog").get_by_role("button", name="Sign out")
                            if destination == "menu"
                            else exit_button
                        )
                        expect(action).to_be_in_viewport()
                        with page.expect_response("**/auth/v1/logout*"):
                            action.click()
                        expect(exit_button).to_have_count(0)
                        page.goto(base + "/#/cases")
                        expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
                    page.close()
            finally:
                browser.close()

    def test_local_demo_sign_out(self) -> None:
        with local_server() as base, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                for width in (1440, 320):
                    ctx = browser.new_context(
                        viewport={"width": width, "height": 820}, reduced_motion="reduce"
                    )
                    page = ctx.new_page()
                    page.goto(base + "/#/pay")
                    expect(page.get_by_text("● Live")).to_be_visible()
                    other = ctx.new_page()
                    other.goto(base + "/#/investigate")
                    expect(other.get_by_text("● Live")).to_be_visible()
                    sign_out = page.get_by_role("button", name="Sign out", exact=True)
                    expect(sign_out).to_be_in_viewport()
                    with page.expect_response("**/v1/demo/logout") as response:
                        sign_out.click()
                    self.assertEqual(response.value.status, 200)
                    expect(other.get_by_role("heading", name="Signed out")).to_be_visible()
                    self.assertFalse(any(c["name"] == "ring_demo" for c in ctx.cookies()))
                    page.reload()
                    expect(page.get_by_role("heading", name="Signed out")).to_be_visible()
                    globe = page.locator(".networkStage canvas")
                    expect(globe).to_have_count(1 if width == 1440 else 0)
                    if width == 1440:
                        page.set_viewport_size({"width": 960, "height": 820})
                        expect(globe).to_have_count(0)
                        page.set_viewport_size({"width": width, "height": 820})
                        expect(globe).to_be_visible()
                    expect(page.locator(".networkStage button, .accessBack")).to_have_count(0)
                    expect(page.locator(".networkStage canvas")).to_have_count(
                        int(width > 1024)
                    )
                    page.get_by_role("link", name="Threadturn home").click()
                    expect(page).to_have_title("Threadturn · Payment investigations")
                    page.go_back()
                    page.get_by_role("button", name="Continue local demo").click()
                    expect(page.get_by_text("● Live")).to_be_visible()
                    expect(sign_out).to_be_in_viewport()
                    ctx.close()
            finally:
                browser.close()

    def test_workspace_navigation(self) -> None:
        with local_server() as base, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                for width in (1366, 390):
                    page = browser.new_page(viewport={"width": width, "height": 820})
                    page.goto(base + "/#/investigate")
                    nav = page.get_by_role("navigation", name="Workspaces")
                    for title in (
                        "Investigation",
                        "Payments",
                        "Evaluation",
                        "Ring queue",
                        "Model comparison",
                    ):
                        nav.get_by_role("link", name=title, exact=True).click()
                        expect(page).to_have_title(title + " · Threadturn")
                        expect(nav.locator('[aria-current="page"]')).to_have_text(title)
                        expect(
                            page.get_by_role("heading", name=title, exact=True)
                        ).to_be_visible()
                        self.assertTrue(
                            page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        )
                    page.get_by_role("link", name="Threadturn home").click()
                    expect(page).to_have_title("Threadturn · Payment investigations")
                    page.close()
            finally:
                browser.close()

    def test_case_scroll(self) -> None:
        with local_server() as base, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                for width, height in [(1440, 900), (390, 844), (320, 720)]:
                    page = browser.new_page(viewport={"width": width, "height": height})
                    page.goto(base)
                    page.locator(".loop").wait_for()
                    page.evaluate("document.fonts.ready")
                    amount = page.locator(".readout strong")
                    for percent, value in [
                        (1, "₹948"),
                        (10, "₹948"),
                        (30, "₹740"),
                        (50, "₹663"),
                        (70, "₹406.19"),
                        (100, "₹267"),
                        (30, "₹740"),
                    ]:
                        page.locator("#compare").evaluate(
                            """
                            (track,percent)=>{
                              const panel=track.querySelector('.casePanel')
                              const start=scrollY+track.getBoundingClientRect().top
                              const distance=track.offsetHeight-panel.offsetHeight
                              window.scrollTo(0,start-parseFloat(getComputedStyle(panel).top)
                                  +distance*percent/100)
                            }
                        """,
                            percent,
                        )
                        expect(amount).to_have_text(value)
                        legs = (percent + 19) // 20
                        expect(page.locator(".activeArc circle")).to_have_attribute(
                            "stroke-dasharray", f"{legs} 5"
                        )
                        if percent == 50:
                            for label in ("Earlier activity", "The loop", "Earlier activity"):
                                page.get_by_role("button", name=label, exact=True).click()
                                expect(amount).to_have_text(value)
                        if percent == 100:
                            expect(page.locator(".activeArc path")).to_have_count(5)
                    page.emulate_media(reduced_motion="reduce")
                    expect(page.locator(".activeArc path")).to_have_count(5)
                    page.close()
            finally:
                browser.close()

    def take_payment_photo(self, page: Page) -> None:
        page.get_by_role("button", name="Open camera", exact=True).click()
        video = page.locator(".selfieFrame video")
        expect(video).to_be_visible()
        shutter = page.get_by_role("button", name="Take photo", exact=True)
        expect(shutter).to_be_enabled()
        page.locator(".checkSteps").evaluate(
            "(panel) => Promise.all(panel.getAnimations({subtree:true})"
            ".map(a=>a.finished.catch(()=>{})))"
        )
        shutter.click()
        canvas = page.locator(".paymentCheck canvas")
        expect(canvas).to_have_attribute("width", "320")
        self.assertTrue(
            canvas.evaluate(
                """c => {const [r,g,b,a]=c.getContext('2d').getImageData(100,100,1,1).data;
            return g > r && g > b && a === 255}"""
            )
        )
        self.assertEqual(page.evaluate("window.deviceTrack.readyState"), "ended")

    def confirm_payment(self, page: Page) -> None:
        submit = page.get_by_role("button", name="Confirm and send")
        expect(page.get_by_role("button", name="Use my location")).to_have_count(0)
        self.take_payment_photo(page)
        expect(submit).to_be_disabled()
        page.get_by_role("button", name="Use my location").click()
        expect(page.locator(".paymentCheck")).to_contain_text("12.34, 56.78")
        with page.expect_request("**/verify") as sent:
            submit.click()
        self.assertEqual(
            sent.value.post_data_json,
            {"approve": True, "photo_confirmed": True, "location_confirmed": True},
        )

    def test_device_wallet(self) -> None:
        from unittest.mock import patch

        from ring_review.app import create_app

        with patch.dict(
            os.environ, {"RING_DEVICE_CHECK": "1", "RING_MODEL": "mock", "RING_VIEW": "empty"}
        ):
            device_app = create_app(None, None)
        with local_server(device_app) as base, sync_playwright() as driver:
            browser = driver.chromium.launch(
                executable_path=os.getenv("RING_BROWSER_PATH"),
                args=["--use-fake-device-for-media-stream"],
            )
            try:
                page = browser.new_page(
                    viewport={"width": 1280, "height": 720},
                    permissions=["camera", "geolocation"],
                    geolocation={"latitude": 12.34, "longitude": 56.78},
                )
                # Exercise the real video and canvas path with a known synthetic frame.
                page.add_init_script("""navigator.mediaDevices.getUserMedia=async()=>{
                    const c=document.createElement('canvas');
                    c.width=320; c.height=240;
                    const ctx=c.getContext('2d');
                    const stream=c.captureStream(24);
                    window.deviceTrack=stream.getVideoTracks()[0];
                    const paint=()=>{
                        if(stream.active){
                            ctx.fillStyle='#087f42';
                            ctx.fillRect(0,0,320,240);
                            requestAnimationFrame(paint);
                        }
                    };
                    paint();
                    return stream;
                }""")

                errors: list[str] = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(base + "/#/pay")
                sender = page.locator(".Sender .funds strong")
                receiver = page.locator(".Receiver .funds strong")
                notice = page.locator(".incoming")
                expect(sender).to_have_text("₹10,000.00")
                expect(receiver).to_have_text("₹10,000.00")
                expect(page.locator(".wire")).to_have_count(0)
                page.get_by_label("Recipient", exact=True).select_option("c")
                expect(page.locator(".Receiver .profile")).to_contain_text("Account C")
                self.assertTrue(
                    page.evaluate("document.documentElement.scrollHeight <= innerHeight")
                )
                amount = page.get_by_label("Amount in rupees")
                amount.fill("300")
                send = page.get_by_role("button", name="Send payment")
                send.evaluate("button => { button.click(); button.click() }")
                expect(page.locator(".corridor")).to_have_attribute("data-phase", "pending")
                expect(receiver).to_have_text("₹10,000.00")
                self.take_payment_photo(page)
                page.get_by_role("button", name="Back to photo").click()
                expect(receiver).to_have_text("₹10,000.00")
                self.confirm_payment(page)
                expect(notice).to_contain_text("Payment received")
                expect(receiver).to_have_text("₹10,300.00")
                expect(sender).to_have_text("₹9,700.00")
                expect(page.locator(".Receiver .entry")).to_have_count(1)
                expect(page.locator(".Sender .entry")).to_have_count(1)
                page.locator(".Receiver summary").click()
                expect(page.locator(".Receiver details")).to_contain_text("mock")
                page.screenshot(path="test-results/device-allow.png")
                page.emulate_media(reduced_motion="reduce")
                page.set_viewport_size({"width": 320, "height": 720})
                amount.fill("1.25")
                send.click()
                self.confirm_payment(page)
                expect(receiver).to_have_text("₹10,301.25")
                amount.fill("2")
                send.click()
                expect(page.get_by_role("button", name="Use my location")).to_have_count(0)
                page.get_by_role("button", name="Decline", exact=True).click()
                expect(page.locator(".corridor")).to_have_attribute("data-phase", "declined")
                expect(receiver).to_have_text("₹10,301.25")
                self.assertTrue(
                    page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                )
                self.assertEqual(errors, [])
            finally:
                browser.close()

    def test_dual_wallet(self) -> None:
        from ring_review.app import create_app

        with local_server(create_app(None, None)) as base, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 720})
                errors: list[str] = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(base + "/#/pay")
                sender = page.locator(".Sender .funds strong")
                receiver = page.locator(".Receiver .funds strong")
                notice = page.locator(".incoming")
                expect(sender).to_have_text("₹10,000.00")
                expect(receiver).to_have_text("₹10,000.00")
                expect(page.locator(".wire")).to_have_count(0)
                page.get_by_label("Recipient", exact=True).select_option("c")
                expect(page.locator(".Receiver .profile")).to_contain_text("Account C")
                self.assertTrue(
                    page.evaluate("document.documentElement.scrollHeight <= innerHeight")
                )
                amount = page.get_by_label("Amount in rupees")
                amount.fill("300")
                send = page.get_by_role("button", name="Send payment")
                send.evaluate("button => { button.click(); button.click() }")
                expect(page.locator(".corridor")).to_have_attribute("data-phase", "pending")
                expect(receiver).to_have_text("₹10,000.00")
                expect(notice).to_contain_text("Payment received")
                expect(receiver).to_have_text("₹10,300.00")
                expect(sender).to_have_text("₹9,700.00")
                expect(page.locator(".Receiver .entry")).to_have_count(1)
                expect(page.locator(".Sender .entry")).to_have_count(1)
                page.locator(".Receiver summary").click()
                expect(page.locator(".Receiver details")).to_contain_text("mock")
                page.screenshot(path="test-results/dual-allow.png")
                page.emulate_media(reduced_motion="reduce")
                page.set_viewport_size({"width": 320, "height": 720})
                amount.fill("1.25")
                send.click()
                expect(receiver).to_have_text("₹10,301.25")
                self.assertTrue(
                    page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                )
                self.assertEqual(errors, [])
            finally:
                browser.close()

    def test_payment_and_investigation(self) -> None:
        from tempfile import TemporaryDirectory

        from ring_review.app import create_app

        with TemporaryDirectory() as folder, sync_playwright() as driver:
            db = Path(folder) / "test.sqlite"
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                with local_server(create_app(None, None, database=db)) as base:
                    ctx = browser.new_context()
                    customer = ctx.new_page()
                    customer.set_viewport_size({"width": 390, "height": 844})
                    customer.goto(base)
                    customer.get_by_role("link", name="Payment User").click()
                    admin = ctx.new_page()
                    admin.goto(base)
                    admin.get_by_role("link", name="Fraud Investigator").click()
                    expect(admin.get_by_text("● Live")).to_be_visible()
                    admin.get_by_text("Scenario and risk settings").click()
                    admin.get_by_label("Dataset").select_option("relay")
                    expect(customer.locator(".source")).to_contain_text("relay")
                    admin.get_by_label("Mock workflow").select_option("suspicious")
                    admin.get_by_role("button", name="Apply settings").click()
                    expect(customer.locator(".source")).to_contain_text("suspicious")
                    customer.get_by_label("Amount in rupees").fill("12.50")
                    customer.get_by_role("button", name="Send payment").click()
                    expect(admin.locator("aside .pill")).to_have_text("verification required")
                    choices = admin.get_by_label("Inspect a node or edge")
                    choices.select_option("account:a")
                    expect(admin.get_by_test_id("element")).to_contain_text("Account opened")
                    customer.get_by_role("button", name="Verify payment").click()
                    customer.get_by_role("button", name="Confirm without photo").click()
                    expect(admin.locator("aside .pill")).to_have_text("settled")
                    choices.select_option("event:tx0")
                    inspector = admin.get_by_test_id("element")
                    expect(inspector.locator(".inr")).to_have_text("₹500.00")
                    expect(inspector.locator(".inspectState")).to_have_text("Settled")
                    expect(inspector.locator(".parties")).to_contain_text("Account C")
                    expect(inspector).not_to_contain_text("amount_paise")
                    inspector.get_by_role("button", name="Close inspector").click()
                    expect(inspector).to_have_count(0)
                    admin.get_by_role("button", name="Dismiss").click()
                    expect(admin.locator("aside")).to_contain_text("Recorded · dismiss")
                    for page in (admin, customer):
                        self.assertTrue(
                            page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        )
                    admin.screenshot(path="test-results/investigation.png", full_page=True)
                    customer.screenshot(path="test-results/payment.png", full_page=True)
                    ctx.close()
                with local_server(create_app(None, None, database=db)) as base:
                    page = browser.new_page()
                    page.goto(base + "/#/investigate")
                    expect(page.locator("aside")).to_contain_text("Recorded · dismiss")
                    page.close()
            finally:
                browser.close()

    def test_historical_recipient(self) -> None:
        from tempfile import TemporaryDirectory

        from ring_review.app import create_app
        from scripts.prepare_replay import main as prepare

        prepare()
        with TemporaryDirectory() as folder, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                db = Path(folder) / "replay.sqlite"
                with local_server(create_app(None, None, database=db)) as base:
                    ctx = browser.new_context(viewport={"width": 1440, "height": 970})
                    wallet = ctx.new_page()
                    wallet.set_viewport_size({"width": 390, "height": 844})
                    dashboard = ctx.new_page()
                    errors: list[str] = []
                    for page in (wallet, dashboard):
                        page.on("pageerror", lambda e: errors.append(str(e)))
                    wallet.goto(base + "/#/pay")
                    dashboard.goto(base + "/#/investigate")
                    expect(dashboard.get_by_text("● Live")).to_be_visible()
                    wallet.get_by_role("button", name="Start historical replay").click()
                    expect(wallet.get_by_label("Amount in rupees")).to_have_value("300")
                    expect(dashboard.locator(".focusLine")).to_contain_text("Historical")
                    wallet.get_by_role("button", name="Send payment").click()
                    banner = dashboard.locator(".focusLine")
                    expect(banner).to_have_attribute("data-phase", "pending")
                    expect(banner).to_contain_text("X · New payer → C · Recipient")
                    initial = ctx.request.get(base + "/v1/ledger").json()
                    self.assertEqual(len(initial["payments"]), 11)
                    expect(banner).to_have_attribute("data-phase", "verification_required")
                    expect(dashboard.locator(".cycle").first).to_contain_text(
                        "Historical cycle"
                    )
                    expect(wallet.get_by_role("button", name="Verify payment")).to_be_visible()
                    incoming = wallet.locator(".incoming")
                    credit = wallet.locator(".Receiver .funds strong")
                    expect(incoming).to_contain_text("Awaiting verification")
                    expect(credit).to_have_text("₹10,000.00")
                    expect(wallet.locator(".parcel.deliver")).to_have_count(0)
                    for selector in (
                        ".focusLine",
                        ".graphKey .verify b",
                        ".graphKey .candidate b",
                    ):
                        expect(dashboard.locator(selector).first).to_have_css(
                            "color", "rgb(217, 119, 6)"
                        )
                    expect(dashboard.locator(".amountRow .pill")).to_have_css(
                        "color", "rgb(100, 116, 139)"
                    )
                    expect(dashboard.locator(".graphKey .settledEdge b")).to_have_css(
                        "color", "rgb(22, 163, 74)"
                    )
                    expect(dashboard.locator(".graphKey .settledEdge")).to_have_css(
                        "background-color", "rgba(0, 0, 0, 0)"
                    )
                    # Capture the real canvas after the live pending-to-verify transition.
                    dashboard.wait_for_function(
                        """() => {
                          const canvas = document.querySelector('.signals');
                          const pixels = canvas.getContext('2d').getImageData(
                            0, 0, canvas.width, canvas.height).data;
                          let badges = 0;
                          for (let i=0; i<pixels.length; i+=4)
                            if (pixels[i] === 13 && pixels[i+1] === 148 &&
                                pixels[i+2] === 136 && pixels[i+3] === 255) badges++;
                          // Both returned account scores must have rendered teal markers.
                          return badges > 260;
                        }"""
                    )
                    for width, height in ((1366, 768), (1440, 900), (1536, 864), (1920, 1080)):
                        dashboard.set_viewport_size({"width": width, "height": height})
                        self.assertTrue(
                            dashboard.evaluate(
                                """() => document.documentElement.scrollHeight <= innerHeight &&
                                document.documentElement.scrollWidth <= innerWidth &&
                                ['.score', '.network', '.amountRow', '.floatTools'].every(s =>
                                  document.querySelector(s).getBoundingClientRect().bottom
                                  <= innerHeight)"""
                            )
                        )
                        dashboard.screenshot(path=f"test-results/desk-{width}.png")
                    dashboard.set_viewport_size({"width": 1440, "height": 900})
                    dashboard.locator(".cycle summary").click()
                    cycle = dashboard.locator(".cycle button").first
                    cycle.click()
                    expect(cycle).to_have_attribute("aria-pressed", "true")
                    network = dashboard.locator(".network")
                    expect(network).to_have_attribute("data-trace", "3")
                    dashboard.get_by_role("button", name="Fullscreen graph").click()
                    expect(
                        dashboard.get_by_role("button", name="Exit fullscreen")
                    ).to_be_visible()
                    dashboard.keyboard.press("Escape")
                    expect(
                        dashboard.get_by_role("button", name="Fullscreen graph")
                    ).to_be_visible()
                    dashboard.get_by_role("button", name="Reset", exact=True).click()
                    expect(network).to_have_attribute("data-trace", "0")
                    dashboard.screenshot(path="test-results/recipient.png")
                    dashboard.get_by_role("button", name="Isolate cycle").click()
                    expect(network).to_have_attribute("data-isolate", "true")
                    dashboard.get_by_role("button", name="Show neighborhood").click()
                    expect(network).to_have_attribute("data-isolate", "false")
                    picker = dashboard.get_by_label("Inspect a node or edge")
                    picker.select_option(label="account · C · Recipient")
                    detail = dashboard.get_by_test_id("element")
                    expect(detail).to_contain_text("counterparties")
                    detail.get_by_role("button", name="Expand neighbors").click()
                    dashboard.locator(".stage").screenshot(path="test-results/neighbors.png")
                    dashboard.get_by_role("button", name="Reset", exact=True).click()
                    expect(detail).to_have_count(0)
                    wallet.screenshot(path="test-results/replay-wallet.png", full_page=True)
                    wallet.get_by_role("button", name="Verify payment").click()
                    wallet.get_by_role("button", name="Confirm without photo").click()
                    expect(banner).to_have_attribute("data-phase", "settled")
                    self.assertEqual(
                        len(ctx.request.get(base + "/v1/ledger").json()["payments"]), 12
                    )
                    expect(incoming).to_contain_text("Payment received")
                    expect(credit).to_have_text("₹10,300.00")
                    # A fresh transfer to X must account for X's own settled contact with C.
                    wallet.get_by_label("From account").select_option(label="Account 06")
                    wallet.get_by_label("Recipient", exact=True).select_option(
                        label="X · New payer"
                    )
                    wallet.get_by_label("Amount in rupees").fill("300")
                    wallet.get_by_role("button", name="Send payment").click()
                    expect(banner).to_have_attribute("data-phase", "verification_required")
                    expect(dashboard.locator(".risk")).to_contain_text(
                        "Receiver has direct candidate cycle exposure"
                    )
                    expect(dashboard.locator(".risk")).to_contain_text(
                        "X · New payer → C · Recipient (settled)"
                    )
                    expect(wallet.get_by_role("button", name="Verify payment")).to_be_visible()
                    dashboard.wait_for_function(
                        """() => {
                          const cy = document.querySelector('.canvas')._cyreg.cy;
                          return cy.edges('.cycleEdge.trace').length === 3 &&
                            cy.edges('.trace').some(e =>
                              e.source().data('info').startsWith('X ·')
                              && e.target().data('info').startsWith('C ·'));
                        }"""
                    )
                    dashboard.screenshot(path="test-results/exposure.png")
                    wallet.set_viewport_size({"width": 1366, "height": 768})
                    wallet.get_by_role("button", name="New replay").click()
                    expect(banner).to_contain_text("Historical")
                    dashboard.get_by_text("Scenario and risk settings").click()
                    dashboard.get_by_label("Mock workflow").select_option("critical")
                    dashboard.get_by_role("button", name="Apply settings").click()
                    expect(wallet.locator(".source")).to_contain_text("critical")
                    wallet.get_by_role("button", name="Send payment").click()
                    expect(banner).to_have_attribute("data-phase", "held")
                    dashboard.wait_for_function(
                        """() => {
                          const graph = document.querySelector('.canvas')._cyreg.cy;
                          const held = graph.edges('.held');
                          const cycle = graph.edges('.cycleEdge');
                          return held.length === 1 && held.data('flow') === false &&
                            held.data('tint') === '#DC2626' && cycle.length >= 3 &&
                            cycle.every(edge => edge.data('flow') &&
                              edge.data('tint') === '#D97706');
                        }"""
                    )
                    expect(wallet.get_by_text("Held for review.", exact=False)).to_be_visible()
                    expect(incoming).to_contain_text("Payment held")
                    expect(credit).to_have_text("₹10,000.00")
                    expect(wallet.locator(".Sender .funds strong")).to_have_text("₹10,000.00")
                    expect(wallet.locator(".parcel.deliver")).to_have_count(0)
                    wallet.screenshot(path="test-results/dual-hold.png")
                    self.assertEqual(
                        len(ctx.request.get(base + "/v1/ledger").json()["payments"]), 11
                    )
                    self.assertEqual(errors, [])
                    ctx.close()
            finally:
                browser.close()

    def test_hosted_build(self) -> None:
        site = "https://test-ui.vercel.app"
        api = "https://test-service.onrender.com/v1/health"
        root = Path("test-results/web")
        paths = {
            site + "/": root / "index.html",
            **{site + "/assets/" + p.name: p for p in (root / "assets").iterdir()},
        }

        def serve(route: Route) -> None:
            url = route.request.url
            if url == api:
                route.fulfill(
                    headers={"access-control-allow-origin": site},
                    json={"status": "ok", "scope": "synthetic"},
                )
            elif url in paths:
                route.fulfill(path=paths[url])
            else:
                route.abort()

        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                page = browser.new_page()
                page.route("**/*", serve)
                with page.expect_request(api):
                    page.goto(site + "/#/status")
                expect(page.get_by_role("status")).to_contain_text("Connected")
            finally:
                browser.close()

    def test_isolated_preview(self) -> None:
        root = Path("test-results/preview")
        requests: list[str] = []

        def serve(route: Route) -> None:
            url = route.request.url
            requests.append(url)
            path = url.removeprefix("https://preview.vercel.app/")
            if path in ("", "assets/status.js", "assets/tokens.css", "assets/workspace.css"):
                route.fulfill(path=root / (path or "index.html"))
            else:
                route.abort()

        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                page = browser.new_page()
                page.route("**/*", serve)
                page.goto("https://preview.vercel.app/")
                expect(page.get_by_role("status")).to_contain_text("Illustration preview")
                expect(page.locator("#retry")).to_be_hidden()
                page.locator("summary").click()
                expect(page.get_by_role("row")).to_have_count(5)
                self.assertFalse(any("/v1/" in url for url in requests))
            finally:
                browser.close()

    def test_photo_verification(self) -> None:
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from ring_review.app import create_app

        with TemporaryDirectory() as folder, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                wallet = browser.new_page(viewport={"width": 1366, "height": 820})
                admin = browser.new_page()
                with local_server(create_app(None, None)) as setup:
                    admin.goto(setup)
                    keys = admin.evaluate("""async()=>{
                      const pair=await crypto.subtle.generateKey(
                        {name:"RSA-OAEP",modulusLength:2048,
                         publicExponent:new Uint8Array([1,0,1]),
                         hash:"SHA-256"},true,["wrapKey","unwrapKey"]);
                      const enc=b=>btoa(String.fromCharCode(...new Uint8Array(b)));
                      const hex=b=>Array.from(new Uint8Array(b),v=>v.toString(16)
                         .padStart(2,"0")).join("");
                      const token=hex(crypto.getRandomValues(new Uint8Array(32)));
                      const digest=hex(await crypto.subtle.digest(
                         "SHA-256",new TextEncoder().encode(token)));
                      return [JSON.stringify({public:enc(await crypto.subtle.exportKey(
                        "spki",pair.publicKey)),digest}),JSON.stringify({token,
                        privateKey:enc(await crypto.subtle.exportKey(
                          "pkcs8",pair.privateKey))})]
                    }""")
                public = Path(folder) / "public.json"
                key = Path(folder) / "viewer.json"
                public.write_text(keys[0])
                key.write_text(keys[1])
                with patch.dict(
                    os.environ,
                    {
                        "RING_CAPTURE_CONFIG": str(public),
                        "RING_MOCK_SCENARIO": "suspicious",
                        "RING_VIEW": "empty",
                    },
                ):
                    app_with_camera = create_app(None, None)
                with local_server(app_with_camera) as base:
                    wallet.add_init_script("""(() => {
                      window.calls=0;
                      navigator.mediaDevices.getUserMedia=async()=>{
                        window.calls++;
                        if(window.calls===1)throw new DOMException("Denied","NotAllowedError");
                        if(window.calls===2)throw new DOMException("Absent","NotFoundError");
                        const c=document.createElement('canvas');
                        c.width=c.height=192;
                        const ctx=c.getContext("2d");
                        ctx.fillStyle="#087f72";ctx.fillRect(0,0,192,192);
                        const stream=c.captureStream(10);
                        window.track=stream.getVideoTracks()[0];
                        setTimeout(()=>ctx.fillRect(0,0,192,192),100);
                        return stream;
                      };
                    })()""")
                    admin.goto(base + "/#/investigate")
                    wallet.goto(base + "/#/pay")

                    def click(name: str) -> None:
                        wallet.get_by_role("button", name=name, exact=True).click()

                    wallet.get_by_label("Amount in rupees").fill("300")
                    click("Send payment")
                    click("Verify payment")
                    self.assertEqual(wallet.evaluate("window.calls"), 0)
                    expect(wallet.get_by_role("button", name="Open camera")).to_be_disabled()
                    click("Cancel")
                    expect(wallet.locator(".incoming")).to_contain_text("Awaiting verification")
                    click("Verify payment")
                    sheet = wallet.get_by_role("dialog")
                    expect(sheet).to_contain_text("₹300.00")
                    expect(sheet).to_contain_text("Account B")
                    Path("test-results").mkdir(exist_ok=True)
                    wallet.wait_for_timeout(300)
                    wallet.locator(".Sender").screenshot(path="test-results/consent.png")
                    sheet.get_by_role("checkbox").check()
                    click("Open camera")
                    expect(sheet).to_contain_text("permission denied")
                    click("Open camera")
                    expect(sheet).to_contain_text("Camera unavailable")
                    click("Open camera")
                    click("Capture")
                    self.assertEqual(wallet.evaluate("window.track.readyState"), "ended")
                    click("Retake")
                    expect(sheet.locator("video")).to_be_visible()
                    click("Cancel")
                    self.assertEqual(wallet.evaluate("window.track.readyState"), "ended")
                    click("Verify payment")
                    sheet.get_by_role("checkbox").check()
                    click("Open camera")
                    click("Capture")
                    pixel = "c=>Array.from(c.getContext('2d').getImageData(1,1,1,1).data)"
                    original = sheet.locator("canvas").evaluate(pixel)
                    self.assertGreater(original[1], 100)
                    wallet.route("**/v1/captures?*", lambda r: r.abort(), times=1)
                    click("Submit photo")
                    expect(sheet).to_contain_text("Upload could not be confirmed")
                    click("Submit photo")
                    expect(sheet).to_contain_text("Photo submitted")
                    expect(wallet.locator(".incoming")).to_contain_text("Awaiting verification")
                    expect(wallet.locator(".Receiver .funds strong")).to_have_text("₹10,000.00")
                    admin.get_by_role("button", name="View Capture").click()
                    chooser = admin.get_by_label("Investigator key file")
                    chooser.set_input_files(public)
                    expect(admin.locator(".photoEvidence")).to_contain_text("Cannot open")
                    chooser.set_input_files(key)
                    preview = admin.locator(".photoEvidence canvas")
                    expect(preview).to_be_visible()
                    self.assertEqual(
                        preview.evaluate(
                            "c=>Array.from(c.getContext('2d').getImageData(1,1,1,1).data)"
                        ),
                        original,
                    )
                    wallet.set_viewport_size({"width": 390, "height": 844})
                    wallet.locator(".Sender").screenshot(path="test-results/submit.png")
                    click("Confirm payment")
                    expect(wallet.locator(".incoming")).to_contain_text("Payment received")
                    expect(admin.locator(".photoEvidence")).to_contain_text("approved")
                    admin.get_by_role("button", name="Close capture").click()
                    expect(preview).to_have_count(0)
            finally:
                browser.close()

    def test_without_script(self) -> None:
        with local_server() as base, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                page = browser.new_page(java_script_enabled=False)
                page.goto(base)
                expect(page.get_by_role("status")).to_contain_text("Connection unchecked")
                expect(page.locator("noscript")).to_be_visible()
                page.locator("summary").click()
                expect(page.get_by_role("row")).to_have_count(5)
            finally:
                browser.close()

    def test_live_decision_without_rest_refresh(self) -> None:
        with local_server(create_app(None, None)) as base, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                page = browser.new_page()
                page.goto(base + "/#/investigate")
                expect(page.get_by_text("● Live")).to_be_visible()
                # Freeze REST at the previous revision. The stream must still settle the edge.
                stale = page.request.get(base + "/v1/workspace").json()
                page.route("**/v1/workspace", lambda route: route.fulfill(json=stale))
                demo = page.request.get(base + "/v1/demo", headers={"x-demo": "local"}).json()
                result = page.request.post(
                    base + "/v1/payments",
                    headers={"origin": base, "x-csrf-token": demo["csrf"]},
                    data={
                        "request_id": "stream",
                        "sender": "a",
                        "receiver": "b",
                        "amount_paise": 100,
                    },
                ).json()
                expect(
                    page.get_by_role("button", name="Copy transaction ID")
                ).to_have_attribute("title", result["id"])
                expect(page.locator("aside .pill")).to_have_text("settled")
                expect(page.get_by_text("Account scores", exact=True)).to_be_visible()
                expect(page.locator(".focusLine")).to_have_attribute("data-phase", "settled")
            finally:
                browser.close()

    def test_workspace(self) -> None:
        with local_server() as base, sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.getenv("RING_BROWSER_PATH"))
            try:
                for width, height in [(1440, 900), (390, 844), (320, 720)]:
                    with self.subTest(width=width):
                        self.run_size(browser, base, width, height)
                        print(f"Chromium {width}x{height} passed")
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
