"""Exercise the real mobile UI in an isolated browser context, with the public starter only."""

import argparse
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
import money


def check(page, url):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def inspect(request):
        parts = urlsplit(request.url)
        if parts.scheme in ("http", "https") and (request.method != "GET" or "/api/" in parts.path):
            errors.append(f"{request.method} {parts.path}")

    page.context.on("request", inspect)
    page.set_default_timeout(60000)
    page.goto(url)
    page.locator("#start").click()
    editor = page.frame_locator("iframe")
    bank = editor.locator("input[data-edit=money]").first
    editor.get_by_text("Money", exact=True).first.click()
    expect(bank).to_have_value("2000000")
    bank.fill("1854666")
    bank.blur()
    editor.locator('button[data-act="save"]:visible').last.click()
    expect(editor.locator("#pending")).to_be_hidden(timeout=60000)
    expect(page.locator("#status")).to_have_text("Saved on this device")
    expect(editor.locator('[data-act="local-return"]:visible')).to_have_count(0)
    page.locator("#export").click()
    page.get_by_text("Decrypted save ·", exact=False).first.click()
    with tempfile.TemporaryDirectory() as folder:
        with page.expect_download() as download:
            page.get_by_text("Download file").click()
        assert download.value.suggested_filename == "SARC0002.jsav"
        path = Path(folder) / "SARC0002 (1).jsav"
        download.value.save_as(path)
        items = money.scan(path.read_bytes())["items"]
        assert next(x["value"] for x in items if x["kind"] == "bank") == 1854666
        page.locator("#close").click()
        page.reload()
        page.locator(".open").first.click()
        editor.get_by_text("Money", exact=True).first.click()
        expect(bank).to_have_value("1854666")
        page.locator("#more").click()
        page.get_by_text("Create story setup").click()
        page.locator("#sheet select").select_option("21")
        page.get_by_text("Refuel supported vehicles").click()
        page.get_by_text("Create copy").click()
        page.locator("#wait").wait_for(state="hidden")
        page.locator("#back").click()
        page.locator("#cards .open").nth(1).wait_for()
        expect(page.locator("#cards")).to_contain_text("Night Drive")
        # Cards appear while the worker is still closing the last save. Go
        # through the visible file chooser after the busy overlay has cleared.
        page.locator("#wait").wait_for(state="hidden")
        with page.expect_file_chooser() as waiting:
            page.locator("#import").click()
        waiting.value.set_files(path)
        editor.get_by_text("Money", exact=True).first.click()
        expect(bank).to_have_value("1854666")
    assert not errors, errors
    print("Verified starter, save, local storage, export, story setup and import.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default="http://127.0.0.1:17878/mobile/")
    parser.add_argument("--browser", choices=["chromium", "webkit"], default="chromium")
    parser.add_argument("--executable")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = getattr(playwright, args.browser).launch(executable_path=args.executable)
        try:
            check(
                browser.new_page(viewport={"width": 375, "height": 812}, has_touch=True, is_mobile=True),
                args.url,
            )
        finally:
            browser.close()
