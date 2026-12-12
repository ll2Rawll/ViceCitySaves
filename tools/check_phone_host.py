"""Phone > loopback service > memory cloud > independent read-back. No real Xbox calls."""

import argparse
from pathlib import Path
import http.client
import sys
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "phone_host")]
from test_xbox_place_152 import Cloud, KEYS, X, template
from session import Session, PrivateHTTP, ORIGIN
from xbox_slot import XboxSlot

OUT = ROOT / "build_out/phone-host"
FIXTURE = "fixture.player.ts.net"


def exercise(case, server, options):
    width = 375 if options.browser == "webkit" else 360
    actions = []
    errors = []

    # Substitute the loopback test server for the private network. The fixture
    # injects Serve's login header. No pairing secret or test file leaves this PC.
    def proxy(route):
        req = route.request
        path = urlsplit(req.url).path
        body = req.post_data_buffer or b""
        h = {
            "Origin": ORIGIN,
            "Tailscale-User-Login": "test-player",
            "Content-Type": "application/octet-stream",
            "Authorization": req.headers.get("authorization", ""),
            "Access-Control-Request-Method": "POST",
        }
        conn = http.client.HTTPConnection(*server.server_address, timeout=30)
        conn.request(req.method, path, headers=h, body=body)
        r = conn.getresponse()
        actions.append((path, len(body), r.status))
        print(*actions[-1], flush=True)
        headers = {k.lower(): v for k, v in r.headers.items()}
        headers["access-control-allow-origin"] = req.headers.get("origin", ORIGIN)
        route.fulfill(status=r.status, body=r.read(), headers=headers)
        conn.close()

    with sync_playwright() as pw:
        b = getattr(pw, options.browser).launch(executable_path=options.executable)
        p = b.new_page(viewport={"width": width, "height": 812}, is_mobile=True, has_touch=True)
        p.set_default_timeout(60000)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "request",
            lambda r: errors.append("Unexpected POST")
            if r.method == "POST" and urlsplit(r.url).hostname != FIXTURE
            else None,
        )
        p.route("https://" + FIXTURE + ":8443/**", proxy)
        try:
            p.goto(options.url)
            p.locator("#cloud").click()
            p.locator("#sheet input").fill("not a valid host")
            p.get_by_text("Pair this phone").click()
            assert actions == []
            p.locator("#sheet input").fill(FIXTURE + " " + server.session.pairing)
            p.get_by_text("Pair this phone").click()
            expect(p.locator("#sheetTitle")).to_have_text("Phone test", timeout=20000)
            p.locator("#sheet select").select_option("SARC0003")
            p.get_by_text("Open a local copy").click()
            editor = p.frame_locator("iframe")
            editor.get_by_text("Money", exact=True).first.click()
            money = editor.locator("input[data-edit=money]").first
            money.fill("1912345")
            money.blur()
            p.locator("#sendXbox").click()
            p.get_by_text("Review Test drive").click()
            expect(p.locator("#sheetTitle")).to_have_text("Save edits first")
            p.locator("#close").click()
            editor.locator("button[data-act=save]:visible").last.click()
            expect(editor.locator("#pending")).to_be_hidden(timeout=60000)
            for cancel in [True, False]:
                p.locator("#sendXbox").click()
                p.get_by_text("Review Test drive").click()
                expect(p.locator("#sheetTitle")).to_have_text("Review Xbox transfer", timeout=20000)
                send = p.get_by_text("Replace SARC0003 on Xbox")
                expect(send).to_be_disabled()
                assert not case.c.storage.writes
                assert all(size <= 64 for _, size, _ in actions)
                if cancel:
                    p.get_by_text("Cancel", exact=True).click()
                    continue
                p.locator("#sheet input[type=checkbox]").check()
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
                p.screenshot(path=OUT / (options.browser + "-review.png"))
                send.click()
            expect(p.locator("#sheetTitle")).to_have_text("Xbox cloud verified", timeout=60000)
            assert case.c.storage.writes == ["SARC0003,savedGame"]
            m, _ = case.c.storage.manifest("SARC0003,savedGame")
            data = next(a for a in m["atoms"] if a["name"] == X.BLOB_DATA)
            read, h = X.decode(case.c.storage.download(data["atom"]), KEYS)
            assert h.slot == "SARC0003"
            items = case.c.app.money.scan(read)["items"]
            assert next(v["value"] for v in items if v["kind"] == "bank") == 1912345
            assert not errors, errors
            print("Verified one authorized replacement and exact phone edit in simulated storage")
        except Exception:
            print(p.locator("body").inner_text()[-385:], errors[:2])
            p.screenshot(path=OUT / (options.browser + "-failure.png"))
            raise
        finally:
            b.close()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:17878/mobile/")
    parser.add_argument("--browser", choices=["chromium", "webkit"], default="chromium")
    parser.add_argument("--executable")
    args = parser.parse_args()
    if args.url not in ("http://127.0.0.1:17878/mobile/", ORIGIN + "/ViceCitySaves/mobile/"):
        parser.error("Use the local build or published mobile page")
    OUT.mkdir(exist_ok=True, parents=True)
    case = Cloud()
    case.setUp()
    try:
        case.c.identity = {"gamertag": "Phone test", "xuid": "1000"}
        initial = (ROOT / "mobile/starter.jsav").read_bytes()
        raw = X.encode(initial, template(X.XBOX, slot="SARC0003", title="Test drive"), KEYS)
        case.c.storage.add("SARC0003,savedGame", {X.BLOB_DATA: raw, X.BLOB_HEADER: X.save_game_header(raw)})
        case.c.download()
        session = Session(XboxSlot(case.c, "SARC0003", probe=lambda c: "1000"))
        with PrivateHTTP(session, "test-player") as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                exercise(case, server, args)
            finally:
                server.shutdown()
                thread.join()
    finally:
        case.tearDown()


if __name__ == "__main__":
    run()
