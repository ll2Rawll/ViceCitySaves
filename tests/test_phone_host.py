"""Real editor serializers and fake Xbox storage. No Xbox credentials or cloud writes."""

import hashlib
import http.client
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "phone_host")]
from test_xbox_place_152 import Cloud, story_jsav, KEYS, X
from xbox_cloud.common import safe_file
from session import PrivateHTTP, Session, ORIGIN
from xbox_slot import XboxSlot, Stop
from host import network


class Phone(Cloud):
    def setUp(self):
        super().setUp()
        self.c.identity = {"xuid": "1000", "gamertag": "Test player"}
        self.c.download()
        self.now = 1
        self.player = "1000"
        self.slot = XboxSlot(self.c, "SARC0003", probe=lambda c: self.player)
        self.link = Session(self.slot, lambda: self.now)
        self.token = self.link.call("/v1/pair", self.link.pairing, b"")["token"]

    def call(self, path, data=b""):
        return self.link.call("/v1/" + path, self.token, data)

    def payload(self, data, slot="SARC0003"):
        ticket = self.call("review", hashlib.sha256(data).hexdigest().encode())
        return (ticket["review"] + " " + slot + "\n").encode() + data

    def finish(self, payload):
        self.call("send", payload)
        self.link.waiter.join(15)
        return self.call("status")

    def test_verified_download_edit_send_and_recovery(self):
        self.assertEqual(self.call("read", b"SARC0003"), story_jsav())
        save = story_jsav(721)
        msg = self.payload(save)
        result = self.finish(msg)
        self.assertEqual(result["state"], "verified")
        self.assertFalse(result["consoleLoaded"])
        self.assertEqual(self.c.storage.writes, ["SARC0003,savedGame"])
        m, _ = self.c.storage.manifest("SARC0003,savedGame")
        atom = next(x for x in m["atoms"] if x["name"] == X.BLOB_DATA)
        self.assertEqual(X.decode(self.c.storage.download(atom["atom"]), KEYS)[0], save)
        with self.assertRaises(Stop):
            self.call("send", msg)
        self.c.load_transfer()
        self.assertTrue(self.c.restore_point)
        self.assertEqual(self.c.transfer["status"], "verified")
        self.c.upload(restore=True)
        m, _ = self.c.storage.manifest("SARC0003,savedGame")
        atom = next(x for x in m["atoms"] if x["name"] == X.BLOB_DATA)
        self.assertEqual(X.decode(self.c.storage.download(atom["atom"]), KEYS)[0], story_jsav())

    def test_account_switch_cannot_read_or_write(self):
        msg = self.payload(story_jsav(22))
        self.player = "2000"
        with self.assertRaisesRegex(Stop, "account_changed"):
            self.call("read", b"SARC0003")
        self.assertEqual(self.finish(msg)["error"], "account_changed")
        self.assertFalse(self.c.storage.writes)

    def test_changed_slot_credential_content_and_expiry(self):
        for other in ("SARC0015", "SARC0001", "../"):
            with self.assertRaises(Stop):
                XboxSlot(self.c, other, probe=lambda c: self.player)
        with self.assertRaises(Stop):
            self.link.call("/v1/pair", self.token, b"")
        with self.assertRaises(Stop):
            self.link.call("/v1/read", "someone-else", b"SARC0003")
        with self.assertRaises(Stop):
            self.call("read", b"../")
        with self.assertRaises(Stop):
            self.call("send", self.payload(story_jsav(33), "SARC0015"))
        good = self.payload(story_jsav(33))
        with self.assertRaises(Stop):
            self.call("send", good + b"X")
        with self.assertRaises(Stop):
            self.call("send", good)
        expired = self.payload(story_jsav(33))
        self.now += 125
        with self.assertRaises(Stop):
            self.call("send", expired)
        self.now += 1900
        with self.assertRaises(Stop):
            self.call("read", b"SARC0003")
        self.assertFalse(self.c.storage.writes)

    def test_active_account_must_match_backup_before_pairing(self):
        self.c.identity["xuid"] = "2000"
        self.c.storage.identity.xuid = "2000"
        self.c.storage.target["xuid"] = "2000"
        with self.assertRaisesRegex(Stop, "account_changed"):
            XboxSlot(self.c, "SARC0003", probe=lambda c: "2000")

    def test_replaced_snapshot_cannot_be_read(self):
        save = self.c.saves[0]
        safe_file(self.c.batch, save["original"]).write_bytes(b"changed")
        with self.assertRaisesRegex(Stop, "workspace_changed"):
            self.call("read", b"SARC0003")

    def test_disconnect_revokes_access_and_code_is_one_time(self):
        session = Session(self.slot, lambda: self.now)
        old = session.pairing
        session.call("/v1/pair", old, b"")
        with self.assertRaises(Stop):
            session.call("/v1/pair", old, b"")
        self.call("close")
        with self.assertRaises(Stop):
            self.call("read", b"SARC0003")
        session = Session(self.slot, lambda: self.now)
        self.now += 301
        with self.assertRaises(Stop):
            session.call("/v1/pair", session.pairing, b"")

    def test_invalid_jsav_stops_before_write(self):
        self.assertEqual(self.finish(self.payload(b"JSAVbad"))["error"], "invalid_save")
        self.assertFalse(self.c.storage.writes)

    def test_changed_cloud_is_preserved(self):
        msg = self.payload(story_jsav(22))
        self.c.storage.versions["SARC0003,savedGame"] += 1
        self.assertEqual(self.finish(msg)["state"], "stopped")
        self.assertEqual(self.c.storage.writes, [])

    def test_partial_handoff_never_reports_success(self):
        msg = self.payload(story_jsav(71))
        with patch.object(self.c.storage, "release_lock", side_effect=OSError()):
            self.assertEqual(self.finish(msg)["error"], "handoff_pending")
        with self.assertRaises(Stop):
            self.call("send", msg)
        self.assertEqual(len(self.c.storage.writes), 1)

    def test_protected_http(self):
        with PrivateHTTP(self.link, "phone-user") as server:
            self.assertEqual(server.server_address[0], "127.0.0.1")

            def request(origin=ORIGIN, login="phone-user", method="POST", token=self.token):
                conn = http.client.HTTPConnection(*server.server_address, timeout=5)
                headers = {
                    "Origin": origin,
                    "Tailscale-User-Login": login,
                    "Authorization": "Bearer " + token,
                    "Access-Control-Request-Method": "POST",
                    "Content-Type": "application/octet-stream",
                }
                conn.request(method, "/v1/status", body=b"", headers=headers)
                server.handle_request()
                r = conn.getresponse()
                data = r.read()
                conn.close()
                return r.status, r.headers.get("Access-Control-Allow-Origin"), data

            self.assertEqual(request(method="OPTIONS")[:2], (204, ORIGIN))
            self.assertEqual(request(origin="https://untrusted.invalid")[:2], (403, None))
            self.assertEqual(request(login="different-user")[:2], (403, None))
            self.assertEqual(request(login="")[:2], (403, None))
            self.assertEqual(request(token="")[:2], (403, ORIGIN))
            self.assertEqual(json.loads(request()[2]), {"state": "ready"})

    def test_serve_requires_personal_network(self):
        config = {
            "Self": {"DNSName": "guest.name.ts.net.", "UserID": 12},
            "User": {"12": {"LoginName": "phone-user"}},
            "BackendState": "Running",
        }
        with patch("host.subprocess.check_output", side_effect=[json.dumps(config), "{}"]):
            self.assertEqual(network("tailscale"), ("guest.name.ts.net", "phone-user"))
        with patch("host.subprocess.check_output", side_effect=[json.dumps(config), '{"TCP":{"8443":{}}}']):
            with self.assertRaisesRegex(Stop, "port_in_use"):
                network("tailscale")
