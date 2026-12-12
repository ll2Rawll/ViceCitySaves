"""Run interactively inside one player's private Windows 11 session."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / p) for p in ("phone_host", "engine", "engine/workers", "vendor")]

from session import PrivateHTTP, Session
from xbox_slot import Stop, XboxSlot, manual
from xbox_cloud.common import GTA6_TITLE_ID
from xbox_cloud.controller import Controller


def network(exe):
    def get(*args):
        return json.loads(subprocess.check_output([str(exe), *args, "--json"], timeout=10).strip() or "{}")

    status = get("status")
    node = status["Self"]
    dns = node["DNSName"].rstrip(".").lower()
    login = status["User"][str(node["UserID"])]["LoginName"]
    if (
        status.get("BackendState") != "Running"
        or not login
        or node.get("Tags")
        or not re.fullmatch(r"[a-z0-9-]+\.[a-z0-9-]+\.ts\.net", dns)
    ):
        raise Stop("private_network_required")
    config = get("serve", "status") or {}
    if "8443" in (config.get("TCP") or {}) or any(k.endswith(":8443") for k in (config.get("Web") or {})):
        raise Stop("port_in_use")
    return dns, login


def start(c, exe, dns, login):
    print("Close ViceCitySaves and fully quit GTA VI. Let the console finish syncing.")
    print("Use only your own Windows session and your own phone. Tailscale account:", login)
    if input("Sign in directly in the Windows Xbox app. Press Enter when ready, or type Q to quit. ").strip():
        return
    c.sign_in()
    tag = c.identity.get("gamertag")
    if not tag or not c.games:
        raise Stop("check_xbox_app")
    if (
        input(f"Xbox player: {tag}. Type your gamertag to download your cloud backup: ").strip().casefold()
        != tag.casefold()
    ):
        raise Stop("account_changed")
    c.confirm(GTA6_TITLE_ID)
    if c.storage.identity.xuid != c.identity["xuid"]:
        raise Stop("account_changed")
    c.download()
    print("Local Xbox backup:", c.batch)
    if not any(manual(s["slot"]) for s in c.saves):
        raise Stop("spare_required")
    for s in c.saves:
        if manual(s["slot"]):
            print(s["slot"], s["title"], s["savedAt"])
    print("Your paired phone can read your story slots and replace ONE existing spare manual slot.")
    target = (
        input("Type the SARC number of a spare you can overwrite, e.g. SARC0002, or Enter to cancel: ")
        .strip()
        .upper()
    )
    if not target:
        return
    slot = XboxSlot(c, target)
    session = Session(slot)
    with PrivateHTTP(session, login) as server:
        # Foreground Serve is private to the tailnet. No persistent proxy or
        # inbound firewall changes. Stop on exit, including failed startup.
        proc = subprocess.Popen(
            [str(exe), "serve", "--https=8443", f"http://127.0.0.1:{server.server_port}"],
            stdin=subprocess.DEVNULL,
        )
        try:
            time.sleep(1)
            if proc.poll() is not None:
                raise Stop("private_network_required")
            print("\nOn your phone, open https://ll2rawll.github.io/ViceCitySaves/mobile/ and choose Xbox.")
            print("Paste this private pairing line within five minutes. Keep it to yourself.\n")
            print(dns, session.pairing, flush=True)
            print("\nKeep this window open until you see the result. Ctrl+C ends the session.")
            while not session.expired():
                if proc.poll() is not None:
                    raise Stop("private_network_required")
                server.handle_request()
        finally:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=10)
            finally:
                if session.waiter:
                    session.waiter.join()
    print("Phone session ended. Backup and transfer records are in", c.root)


def main():
    if sys.platform != "win32":
        raise Stop("windows_required")
    os.environ["SAVEGARAGE_DESKTOP"] = "1"
    os.environ.pop("SAVEGARAGE_DATA", None)
    import app

    exe = Path(os.environ["ProgramFiles"]) / "Tailscale" / "tailscale.exe"
    if not exe.is_file():
        raise Stop("private_network_required")
    dns, login = network(exe)
    if not app.xbox_keys():
        raise Stop("setup_required")
    c = Controller(app)
    try:
        start(c, exe, dns, login)
    finally:
        c.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Session closed.")
    except Exception as exc:
        code = str(exc) if isinstance(exc, Stop) else getattr(exc, "code", "check_windows")
        print(
            "Stopped.",
            {
                "private_network_required": "Check Tailscale, MagicDNS, HTTPS and Serve on this personal Windows guest.",
                "setup_required": "Finish Xbox format key setup in ViceCitySaves for this Windows user, then close it.",
                "windows_required": "Start this host inside your own isolated Windows 11 session.",
                "check_xbox_app": "Check the Xbox account and that it has played GTA VI.",
                "account_changed": "The signed-in user did not match. Start again with your own account.",
                "spare_required": "Choose a spare manual slot. Create one in the game first if needed.",
                "port_in_use": "Tailscale already has a service on port 8443. No changes were made.",
            }.get(code, "Check Xbox and Tailscale on Windows. Verify the last transfer before trying again."),
        )
        sys.exit(1)
