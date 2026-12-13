#!/usr/bin/env python3
"""Check the Pages site in Chromium. Dev-only dependency: playwright.

Run: python scripts/check_download_site.py [--axe /path/to/axe.min.js]
Install the browser with `python -m playwright install chromium` if needed.
Uses system Chromium when available; never touches saves or external services.
"""
from __future__ import annotations

import argparse
import functools
import json
import re
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "website"
PREFIX = "/ViceCitySaves/"
REPOSITORY = "https://github.com/ll2Rawll/ViceCitySaves"
APP = json.loads((ROOT / "VICECITYSAVES.json").read_text(encoding="utf-8"))
VERSION = APP["version"]
SOURCE_URL = f"{REPOSITORY}/archive/refs/tags/v{VERSION}.zip"


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path.startswith(PREFIX):
            path = "/" + path[len(PREFIX):]
        return super().translate_path(path)

    def log_message(self, *_args):
        pass


def money(text):
    return int(re.sub(r"[^0-9]", "", text))


def check(axe=None):
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(SITE)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    url = base + PREFIX
    report = {"widths": [], "reserve_totals": 0, "os_panels": [], "axe_violations": None}
    errors, failed = [], []
    try:
        with sync_playwright() as p:
            options = {"headless": True}
            if executable := shutil.which("chromium"):
                options["executable_path"] = executable
            browser = p.chromium.launch(**options)
            context = browser.new_context(viewport={"width": 1440, "height": 1000}, reduced_motion="reduce")
            context.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("response", lambda response: failed.append(response.url) if response.status >= 400 else None)
            page.goto(url, wait_until="networkidle")
            assert page.title() == "ViceCitySaves — Your city. Your rules."
            assert page.locator("h1").count() == 1
            download = page.locator(".button-download")
            installer = f"ViceCitySaves-{VERSION}-windows-x64-setup.exe"
            assert download.get_attribute("href") == f"{REPOSITORY}/releases/download/v{VERSION}/{installer}"
            assert f"v{VERSION}" in download.inner_text()
            assert page.locator(".version-pill").inner_text() == f"v{VERSION}"
            assert f"Save Garage {APP['upstreamVersion']}" in page.locator(".download-title").inner_text()
            assert page.locator(".film-source").get_attribute("href") == SOURCE_URL
            for selector in [".download-title .text-link", '.download-links a[href*="/releases/tag/"]']:
                assert page.locator(selector).get_attribute("href") == f"{REPOSITORY}/releases/tag/v{VERSION}"
            assert "Python and dependencies are included" in page.locator(".setup-note").inner_text()
            assert page.locator("html").evaluate("e => e.classList.contains('motion-paused')")
            assert page.locator(".motion-toggle").is_disabled()
            assert page.locator(".ticker-track").evaluate("e=>getComputedStyle(e).animationPlayState") == "paused"

            for width in [320, 360, 390, 768, 1024, 1440, 1920]:
                page.set_viewport_size({"width": width, "height": 900})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Page overflow at {width}"
                assert page.locator("h1>span").bounding_box()["x"] + page.locator("h1>span").bounding_box()["width"] <= width, f"Heading overflow at {width}"
                for selector in [".button-download", "#reserve-amount", ".os-tabs", ".faq"]:
                    box = page.locator(selector).bounding_box()
                    assert box["x"] >= -1 and box["x"] + box["width"] <= width + 1, (width, selector, box)
                report["widths"].append(width)
            page.set_viewport_size({"width": 1440, "height": 1000})

            for feature in ["home", "garage", "wheels"]:
                page.locator(f"#tour-tab-{feature}").click()
                panel = page.locator(f"#tour-{feature}")
                assert panel.is_visible()
                panel.locator("img").scroll_into_view_if_needed()
                page.wait_for_function("selector=>{const i=document.querySelector(selector);return i.complete&&i.naturalWidth>0}", arg=f"#tour-{feature} img")
            page.locator("#tour-tab-home").focus()
            page.keyboard.press("ArrowRight")
            assert page.locator("#tour-tab-garage").get_attribute("aria-selected") == "true"
            page.keyboard.press("End")
            assert page.locator("#tour-tab-wheels").get_attribute("aria-selected") == "true"

            for quarter in range(201):
                value = quarter / 4
                page.locator("#reserve-amount").evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", str(value))
                total = money(page.locator("#reserve-total").inner_text())
                checking = money(page.locator("#checking-amount").inner_text())
                count = int(page.locator("#pending-amount").inner_text().split()[0])
                assert total == quarter * 250000
                assert 0 <= checking <= 2000000
                assert checking + count * 1000000 == total
                assert page.locator(".payment-dots .active").count() == count
                report["reserve_totals"] += 1
            assert page.locator("#checking-amount").inner_text() == "$2,000,000"
            assert page.locator("#pending-amount").inner_text() == "48 × $1M"

            for os in ["windows", "macos", "linux"]:
                page.locator(f"#os-tab-{os}").click()
                panel = page.locator(f"#os-{os}")
                assert panel.is_visible()
                if os == "windows":
                    assert panel.locator(".setup-steps li").count() == 3
                    assert "own desktop window" in panel.inner_text()
                    assert "desktop app" in page.locator(".launch-note").inner_text()
                    assert panel.locator("code").count() == 0
                    assert page.locator("#copy-commands").is_hidden()
                    assert page.locator(".install-instruction").is_hidden()
                    report["os_panels"].append(os)
                    continue
                assert page.locator(".source-download").get_attribute("href") == SOURCE_URL
                assert page.locator(".install-instruction code").inner_text() == f"ViceCitySaves-{VERSION}"
                code = panel.locator("code").inner_text()
                assert "requirements.txt" in code and "--open" in code
                assert len(code.splitlines()) == 3
                page.locator("#copy-commands").click()
                page.wait_for_function("document.querySelector('#copy-status').textContent.includes('Commands copied')")
                assert page.evaluate("navigator.clipboard.readText()") == code
                report["os_panels"].append(os)
            page.locator("#os-tab-windows").focus()
            page.keyboard.press("ArrowLeft")
            assert page.locator("#os-tab-linux").get_attribute("aria-selected") == "true"
            page.evaluate("() => { navigator.clipboard.writeText = async () => {throw new Error('Unavailable')}; }")
            page.locator("#copy-commands").click()
            assert "Commands selected" in page.locator("#copy-status").inner_text()
            assert page.evaluate("getSelection().toString()") == page.locator("#os-linux code").inner_text()

            for item in page.locator(".faq details").all():
                item.locator("summary").click()
                assert item.get_attribute("open") is not None
                assert item.locator("p").is_visible()
                item.locator("summary").click()
            page.locator(".nav-download").click()
            assert page.url.endswith("#download")

            if axe:
                violations = []
                for width in [390, 1440]:
                    page.set_viewport_size({"width": width, "height": 900})
                    page.add_script_tag(path=str(axe))
                    result = page.evaluate("async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}});return r.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))}")
                    violations.extend(result)
                report["axe_violations"] = violations
                assert not violations, json.dumps(violations)

            motion = browser.new_page(reduced_motion="no-preference")
            motion.goto(url, wait_until="networkidle")
            motion.locator(".motion-toggle").click()
            assert motion.locator("html").evaluate("e=>e.classList.contains('motion-paused')")
            motion.reload(wait_until="networkidle")
            assert motion.locator("html").evaluate("e=>e.classList.contains('motion-paused')")
            motion.locator(".motion-toggle").click()
            assert not motion.locator("html").evaluate("e=>e.classList.contains('motion-paused')")
            motion.close()

            nojs = browser.new_page(java_script_enabled=False)
            nojs.goto(url)
            assert nojs.locator(".button-download").get_attribute("href") == download.get_attribute("href")
            assert nojs.locator(".noscript-note a").is_visible()
            nojs.locator(".faq summary").first.click()
            assert nojs.locator(".faq details").first.get_attribute("open") is not None
            nojs.goto(url + "credits.html")
            assert "Save Garage by NotHGM" in nojs.locator("main").inner_text()
            assert nojs.locator(".button").get_attribute("href") == "./"
            nojs.close()
            assert not errors, errors
            assert not failed, failed
            report.update({"javascript_errors": errors, "failed_requests": failed, "keyboard": "passed", "clipboard": "success and fallback passed", "motion": "pause, persistence and OS preference passed", "no_javascript": "download, docs and FAQ passed", "base_path": PREFIX})
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--axe", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.axe), indent=2))
