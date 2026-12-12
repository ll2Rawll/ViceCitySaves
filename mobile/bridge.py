"""Browser-only adapter for the offline subset of the real ViceCitySaves engine.

Runs in one Web Worker. All virtual files are in memory. Only the editor UI can
make calls here. There is no TCP server, Xbox broker, updater, or account login.
"""

import io
import json
import os
import re
import shutil
import sys
from email.message import Message
from pathlib import Path
from urllib.parse import urlsplit

sys.path[:0] = ["/app/engine", "/app/engine/workers", "/app/vendor"]
os.chdir("/app")
import app
import platforms
import xboxsave as X

app.DATA.mkdir(exist_ok=True)
keys = None
ENDPOINTS = set(
    """
state slot local-file drafts patch patch-many restore preview stats savedata
world items items/catalog item-code completion completion/reapply trophies
wardrobe-check outfit-editor outfit-editor/check outfit-editor/import outfit-editor/export
outfit-art outfit-art/remove garments garment-names modded-looks story-hair equip
mymods/char mymods/origwords garage garage/builds garage/mods garage/partswap
garage/share garage/import stunt-edits teleport/ground models3d
""".split()
)


class BrowserRequest(app.H):
    """In-process request using the desktop validation and serializers."""

    def __init__(self, method, path, content_type, data):
        self.command, self.path = method, path
        self.headers = Message()
        self.headers["Content-Type"] = content_type
        self.headers["Content-Length"] = str(len(data))
        self.headers["Host"] = "localhost"
        self.client_address = ("127.0.0.1", 0)
        self.rfile = io.BytesIO(data)

    def _send(self, code, obj=None, raw=None, ctype="application/json; charset=utf-8", headers=None):
        if raw is None:
            raw = json.dumps(obj, ensure_ascii=False).encode("utf8")
        self.answer = [{"status": code, "type": ctype, "headers": headers or {}}, bytes(raw)]
        return self.answer


def close_file():
    if app.STATE.get("localEdit"):
        session = Path(app.STATE["session"])
        app.close_decrypted(app.STATE["selectionId"])
        if session.parent == app.DATA / "decrypted-edits":
            shutil.rmtree(session, ignore_errors=True)


def normalize(filename, data):
    # iOS and Android add suffixes when the same name is saved twice.
    if data.startswith(b"JSAV"):
        match = re.search(r"SARC[0-9]{4}|memory\.dat", filename, re.I)
        return (
            match[0].upper()
            if match and match[0].upper().startswith("SARC")
            else "memory.dat"
            if match
            else "SARC0000"
        )
    return filename


def command(op, options, data):
    global keys
    if op == "keys":
        keys = X.parse_keys(data)
        return [{}]
    if op == "inspect":
        info = platforms.inspect(normalize(options["name"], data), data)
        return [dict(saves=info["saves"], kind=info["kind"], keys=keys is not None)]
    if op == "extract":
        item = platforms.extract(normalize(options["name"], data), data, options["index"], keys)
        app.validate_recovery(item["jsav"])
        meta = {k: item.get(k) for k in ("slot", "name", "title", "platform", "kind")}
        return [meta, item["jsav"], item["container"] or b""]
    if op == "open":
        close_file()
        app.open_decrypted(options["name"], data, subtitle=options["label"])
        # Identical copies in the library must never pick up each other's unsaved edits.
        if options.get("id"):
            slot = app.STATE["slots"][0]
            slot["draftKey"] = app.drafts.key_for(options["id"], data)
        return [dict(selection=app.STATE["selectionId"])]
    if op == "close":
        close_file()
        return [{}]
    if op == "setup":
        app.validate_recovery(data)
        result = app.savedit.story_setup(data, **options)
        app.validate_recovery(result)
        return [{}, result]
    if op == "export":
        if not keys:
            raise app.Fail("xbox_keys_missing")
        slot = options["slot"]
        app.validate_recovery(data)
        # Repack only the selected slot. Never re-sign or upload an account.
        template = options.get("template")
        if template:
            base = bytes(template)
            X.decode(base, keys)
            head = bytearray(base[: X.HDR])
            if options.get("retitle"):
                title = ("VCS - " + options["retitle"]).encode("utf-16-le")[:254]
                head[X.OFF_TITLE : X.OFF_SLOT] = title.ljust(X.OFF_SLOT - X.OFF_TITLE, b"\0")
            head = platforms.retarget(head, slot)
        else:
            head = platforms.make_header(slot, options["label"])
        out = X.encode(data, head, keys, version=X.XBOX)
        packed, _ = platforms.xbox_zip(out, slot, data, keys)
        return [{}, packed]
    if op != "api":
        raise app.Fail("bad_request")
    path = options["path"]
    base = urlsplit(path).path
    if not base.startswith("/api/") or not (
        base[5:] in ENDPOINTS or re.fullmatch(r"/api/outfit-art/[a-zA-Z0-9._-]+", base)
    ):
        return [dict(status=403, type="application/json"), b'{"error":"phone_offline"}']
    req = BrowserRequest(options["method"], path, options.get("mime") or "application/json", data)
    if base == "/api/models3d":
        # No network capabilities in Python. The client handles remote asset availability.
        return req._send(200, app.models3d.index({}))
    if req.command == "GET":
        req._get()
        return req.answer
    if req.command != "POST":
        raise app.Fail("bad_request")
    req.do_POST()
    result = req.answer
    if (
        base in ("/api/patch", "/api/patch-many", "/api/restore")
        and result[0]["status"] < 300
        and app.JOB["status"] != "error"
    ):
        result.append(app.local_result(app.STATE["slots"][0]).read_bytes())
    return result


def invoke(op, raw, buf, template):
    try:
        args = json.loads(raw)
        if template is not None:
            args["template"] = template.to_py()
        result = command(op, args, bytes(buf.to_py()))
        return [json.dumps(result[0], ensure_ascii=False), *result[1:]]
    except Exception as e:
        code = getattr(e, "code", "") or "invalid_file"
        return [json.dumps(dict(error=code))]
