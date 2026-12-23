"""Run the real integrated UI on loopback with temporary review and wallet stores."""

import json
import os
import secrets
import tempfile
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from analysis.phase7.parity import check
from ring_review import investigate
from ring_review.adapter import load
from ring_review.app import create_app
from tests.browser import local_server

OUT = Path("reports/phase7")


def main():
    os.environ.update(
        RING_MODEL="graphsage",
        RING_VIEW="empty",
        RING_VERIFY="3",
        RING_LOCAL_KEY=secrets.token_hex(24),
    )
    result = {}
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ["RING_BROWSER_PATH"])
        investigate.STORE = Path(tmp) / "review.sqlite"
        app = create_app(None, None, loader=load, database=Path(tmp) / "wallet.sqlite")
        with local_server(app) as base:
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            pay = context.new_page()
            admin = context.new_page()
            errors = []
            for p in (admin, pay):
                p.on("pageerror", lambda e: errors.append(str(e)))
                p.set_default_timeout(14000)
            pay.goto(base + "/#/pay")
            admin.goto(base + "/#/investigate")
            expect(admin.get_by_text("● Live")).to_be_visible()
            expect(pay.locator(".source")).to_contain_text("GraphSAGE")
            model = context.request.get(base + "/v1/model").json()
            check(model["provider"] == "graphsage", "provider")
            amount = pay.get_by_label("Amount in rupees")
            amount.fill("300")
            pay.get_by_role("button", name="Send payment").click()
            expect(admin.locator("aside .pill")).to_have_text("verification required")
            before = context.request.get(base + "/v1/workspace").json()
            pay.screenshot(path=OUT / "wallet.png")
            pay.get_by_role("button", name="Verify payment").click()
            pay.get_by_role("button", name="Confirm without photo").click()
            expect(admin.locator("aside .pill")).to_have_text("settled")
            after = context.request.get(base + "/v1/workspace").json()
            a = after["payments"][0]
            check(
                a["assessment"] == before["payments"][0]["assessment"]
                and len(after["payments"]) == 1,
                "assessment drift",
            )
            result["payment"] = dict(
                provider=model["provider"],
                digest=model["artifact_digest"],
                priority=a["assessment"]["priority"],
                decision=a["assessment"]["decision"],
                status=a["status"],
                before=list(before["balances"].values()),
                after=list(after["balances"].values()),
            )
            print(result["payment"], flush=True)
            admin.screenshot(path=OUT / "investigation.png")
            admin.get_by_role("link", name="Ring queue").click()
            admin.get_by_label("Execution").select_option("live")
            t = time.perf_counter()
            admin.get_by_role("button", name="Run detection").click()
            admin.wait_for_selector(".cases tbody button", timeout=100000)
            result["live"] = time.perf_counter() - t
            results = []
            for width, height in [
                (1440, 900),
                (1280, 720),
                (768, 1024),
                (390, 844),
                (320, 720),
            ]:
                admin.set_viewport_size(dict(width=width, height=height))
                admin.goto(base + "/#/cases")
                admin.reload()
                admin.wait_for_selector('option[value="38"]', state="attached")
                t = time.perf_counter()
                admin.get_by_role("button", name="Run detection").click()
                admin.wait_for_selector(".cases tbody button")
                sec = time.perf_counter() - t
                expect(admin.locator(".cases tbody tr")).to_have_count(86)
                if width == 1440:
                    admin.screenshot(path=OUT / "queue.png")
                admin.locator(".cases tbody button").first.click()
                admin.wait_for_selector(".caseNet canvas")
                admin.locator(".cases tbody button").first.click()
                check(admin.locator("tr.marked").count() == 1, "trace")
                admin.locator(".caseNet").scroll_into_view_if_needed()
                admin.evaluate("document.querySelector('.evidenceGrid').scrollIntoView()")
                admin.wait_for_timeout(350)
                admin.screenshot(path=OUT / f"case-{width}.png")
                overflow = admin.evaluate("document.documentElement.scrollWidth-innerWidth")
                print(width, sec, overflow, flush=True)
                results.append(dict(width=width, height=height, seconds=sec, overflow=overflow))
                if width == 1440:
                    admin.get_by_label("Local investigator key").fill(
                        os.environ["RING_LOCAL_KEY"]
                    )
                    admin.get_by_label("Reason").fill(
                        "Request invoice and settlement reconciliation."
                    )
                    admin.get_by_role("button", name="Record decision").click()
                    admin.wait_for_selector("text=Original decision")
                admin.get_by_role("button", name="Back to queue").click()
                admin.get_by_role("button", name="Distribution leads").click()
                expect(admin.locator(".cases tbody tr")).to_have_count(20)
            result["views"] = results
            admin.set_viewport_size(dict(width=1440, height=900))
            admin.get_by_role("link", name="Model comparison").click()
            admin.wait_for_selector('option[value="38"]', state="attached")
            admin.get_by_role("button", name="Run detection").click()
            admin.wait_for_selector("text=Development evaluation")
            admin.screenshot(path=OUT / "evaluation.png")
            admin.get_by_label("Minimum score").fill("1")
            admin.wait_for_selector("text=0 reviews · Precision")
            check(not errors, str(errors))
            context.close()
        browser.close()
    (OUT / "journey.json").write_text(json.dumps(result))


if __name__ == "__main__":
    main()
