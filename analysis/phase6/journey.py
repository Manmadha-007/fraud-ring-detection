"""Chromium rehearsal against a temporary local investigation store."""

import json
import os
import secrets
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from ring_review import investigate as api
from tests.browser import local_server

OUT = api.ROOT / "reports/phase6"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exercise(page, url, width, mode):
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url + "/review")
    page.wait_for_selector("#world option", state="attached")
    page.select_option("#mode", mode)
    start = time.monotonic()
    page.click("#run")
    try:
        page.wait_for_selector("#rank", timeout=95000 if mode == "live" else 6000)
    except Exception:
        print(page.locator("body").inner_text()[:700], errors, flush=True)
        raise
    elapsed = time.monotonic() - start

    def capture(name):
        require(
            page.evaluate("document.documentElement.scrollWidth<=innerWidth"),
            name + " overflow",
        )
        page.screenshot(path=OUT / (name + ".png"))

    if width == 1440:
        capture("queue")
    page.locator("#results tbody button").first.click()
    page.wait_for_selector("#graph")

    def graph_ms():
        return page.evaluate(
            """async () => {
              const t=performance.now();
              for(let i=0;i<10;i++){
                document.querySelector('#reset').click();
                await new Promise(done=>requestAnimationFrame(done))
              }
              return (performance.now()-t)/10
            }"""
        )

    ms = graph_ms()
    page.evaluate("document.querySelector('#back').scrollIntoView()")
    capture("case-" + str(width))
    page.click("#plus")
    page.click("#reset")
    page.locator("#graph [data-e]").first.dispatch_event("click")
    require(page.locator("#row0").get_attribute("class") == "selected", "edge")
    page.click("#tx0")
    page.click("#member0")
    page.click("#relations")
    page.click("#back")
    page.click("#leads")
    page.wait_for_selector("#rank")
    page.locator("#results tbody button").first.click()
    page.wait_for_selector("#graph")
    page.click("#evaluation")
    page.wait_for_selector("#results h2")
    page.wait_for_selector("#results table")
    if width == 1440:
        page.evaluate("document.querySelector('nav').scrollIntoView()")
        capture("evaluation")
    page.click("#strict")
    page.wait_for_selector("#rank")
    page.locator("#results tbody button").first.click()
    page.fill("#reason", "Verify recurring settlement and merchant invoices.")
    page.click("#save")
    require("key" in page.locator("#feedback").inner_text(), "judge")
    page.click("#access summary")
    page.fill("#key", os.environ["RING_LOCAL_KEY"])
    page.click("#unlock")
    page.click("#save")
    page.wait_for_selector("text=ORIGINAL DECISION SNAPSHOT", timeout=6000)
    rid = page.locator("#history").input_value()
    page.reload()
    page.wait_for_selector('#history option[value="' + rid + '"]', state="attached")
    page.select_option("#history", rid)
    page.wait_for_selector("#rank")
    page.click("#saved")
    page.locator("#results button").first.click()
    page.wait_for_selector("text=ORIGINAL DECISION SNAPSHOT")
    require(not errors, str(errors))
    print(width, elapsed, ms, flush=True)
    return dict(width=width, seconds=elapsed, mode=mode, draw_ms=ms)


def main():
    os.environ["RING_LOCAL_KEY"] = secrets.token_hex(24)
    with tempfile.TemporaryDirectory() as tmp, local_server() as url, sync_playwright() as pw:
        api.STORE = Path(tmp) / "test.db"
        browser = pw.chromium.launch(executable_path=os.environ["RING_BROWSER_PATH"])
        data = []
        for w, h in [(1440, 900), (390, 844), (320, 720)]:
            page = browser.new_page(viewport=dict(width=w, height=h))
            data.append(exercise(page, url, w, "live" if w == 1440 else "replay"))
            page.close()
        browser.close()
        (OUT / "browser.json").write_text(json.dumps(data))


if __name__ == "__main__":
    main()
