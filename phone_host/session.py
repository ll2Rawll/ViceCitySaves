"""Local-only transport behind a private Tailscale Serve HTTPS endpoint.

One signed-in Windows user, one browser and at most one attempted write.
There are no credential, arbitrary URL, file path or desktop API endpoints.
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import hashlib
import json
import re
import secrets
import threading
import time

from xbox_slot import Stop

ORIGIN = "https://ll2rawll.github.io"
MAX = 32 * 1024 * 1024
PATHS = {"/v1/pair", "/v1/read", "/v1/review", "/v1/send", "/v1/status", "/v1/close"}


def equal(a, b):
    return bool(a and b and a.isascii() and secrets.compare_digest(a, b))


class Session:
    def __init__(self, slot, clock=time.monotonic):
        self.slot = slot
        self.clock = clock
        self.until = clock() + 300
        self.pairing = secrets.token_urlsafe(18)
        self.token = None
        self.ticket = None
        self.waiter = None
        self.result = {"state": "waiting"}
        self.mutex = threading.Lock()

    def expired(self):
        return self.result["state"] != "sending" and self.clock() >= self.until

    def authorize(self, path, credential):
        if (
            path not in PATHS
            or self.expired()
            or not equal(credential, self.pairing if path == "/v1/pair" else self.token)
        ):
            raise Stop("pair_required")

    def call(self, path, credential, body):
        with self.mutex:
            self.authorize(path, credential)
            if path == "/v1/pair":
                details = self.slot.details()
                self.token = secrets.token_urlsafe(32)
                self.pairing = None
                self.until = self.clock() + 1800
                self.result = {"state": "ready"}
                return dict(details, token=self.token)
            if path == "/v1/status":
                return dict(self.result)
            if path == "/v1/close" and self.result["state"] != "sending":
                self.until = 0
                self.token = None
                return {"closed": True}
            if self.result["state"] != "ready":
                raise Stop("consumed")
            if path == "/v1/read":
                return self.slot.download(body.decode("ascii"))
            if path == "/v1/review":
                digest = body.decode("ascii")
                if not re.fullmatch("[0-9a-f]{64}", digest):
                    raise Stop("invalid_save")
                details = self.slot.details()
                nonce = secrets.token_urlsafe(24)
                self.ticket = (nonce, digest, self.clock() + 120)
                return dict(details, review=nonce)
            if path == "/v1/send":
                # The single-use confirmation is bound to the file digest,
                # the displayed destination, and this account's snapshot.
                ticket, self.ticket = self.ticket, None
                first, _, data = body.partition(b"\n")
                if not ticket or len(first) > 64 or self.clock() >= ticket[2]:
                    raise Stop("review_required")
                expected = ticket[0] + " " + self.slot.target
                if (
                    first != expected.encode("ascii")
                    or not data.startswith(b"JSAV")
                    or len(data) > MAX
                    or not equal(hashlib.sha256(data).hexdigest(), ticket[1])
                ):
                    raise Stop("review_required")
                self.result = {"state": "sending", "stage": "Preparing backup"}
                self.waiter = threading.Thread(target=self._deliver, args=(data,), daemon=False)
                self.waiter.start()
                return {"state": "sending"}
            raise Stop("invalid_request")

    def _deliver(self, data):
        def progress(stage):
            labels = {
                "AcquireLock": "Backing up Xbox saves",
                "IndependentBackupVerified": "Checking cloud revision",
                "BeforeUpdateSavedGame": "Updating the selected slot",
                "UpdateSavedGame": "Checking uploaded files",
                "ReleaseLock": "Reading the cloud copy again",
            }
            if stage in labels:
                with self.mutex:
                    self.result = {"state": "sending", "stage": labels[stage]}

        try:
            receipt = self.slot.send(data, progress)
            result = dict(receipt, state="verified")
        except Exception as exc:
            code = str(exc) if isinstance(exc, Stop) else "check_windows"
            if getattr(exc, "code", None) in {"xbox_finalize_pending", "xbox_verify_pending"}:
                code = "handoff_pending"
            result = {"state": "stopped", "error": code}
        with self.mutex:
            self.until = self.clock() + 300
            self.result = result
        print("Phone transfer:", result.get("error") or "cloud copy verified", flush=True)


class PrivateHTTP(HTTPServer):
    # Only the local HTTPS proxy connects here. Xbox operations remain serialized.
    def __init__(self, session, login):
        if not login or not login.isascii():
            raise Stop("private_network_required")
        self.session = session
        self.login = login
        super().__init__(("127.0.0.1", 0), Handler)
        self.timeout = 1

    def handle_error(self, *args):
        # Never log request bodies, pairing secrets or account metadata.
        pass


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    def log_message(self, *args):
        pass

    def one(self, key):
        values = self.headers.get_all(key) or []
        return values[0] if len(values) == 1 else ""

    def allowed(self):
        return (
            self.path in PATHS
            and self.one("Origin") == ORIGIN
            and equal(self.one("Tailscale-User-Login").lower(), self.server.login.lower())
        )

    def reply(self, status, data):
        binary = isinstance(data, bytes)
        blob = data if binary else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "application/octet-stream" if binary else "application/json")
        self.send_header("Content-Length", str(len(blob)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if self.allowed():
            self.send_header("Access-Control-Allow-Origin", ORIGIN)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "POST")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
            if self.command == "OPTIONS":
                self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()
        self.wfile.write(blob)

    def do_OPTIONS(self):
        ok = self.allowed() and self.one("Access-Control-Request-Method") == "POST"
        self.reply(204 if ok else 403, b"")

    def do_POST(self):
        try:
            if not self.allowed():
                raise Stop("forbidden")
            auth = self.one("Authorization")
            if not auth.startswith("Bearer "):
                raise Stop("pair_required")
            credential = auth[7:]
            self.server.session.authorize(self.path, credential)
            length = self.one("Content-Length")
            cap = MAX + 65 if self.path == "/v1/send" else 64
            if (
                self.headers.get("Transfer-Encoding")
                or self.headers.get("Content-Encoding")
                or self.one("Content-Type") != "application/octet-stream"
                or not re.fullmatch("[0-9]{1,8}", length)
                or int(length) > cap
            ):
                raise Stop("invalid_request")
            body = self.rfile.read(int(length))
            if len(body) != int(length):
                raise Stop("invalid_request")
            result = self.server.session.call(self.path, credential, body)
            self.reply(200, result)
        except Stop as exc:
            self.reply(403 if str(exc) in {"pair_required", "forbidden"} else 409, {"error": str(exc)})
        except (ValueError, UnicodeError):
            self.reply(400, {"error": "invalid_request"})
        except Exception:
            self.reply(503, {"error": "check_windows"})
