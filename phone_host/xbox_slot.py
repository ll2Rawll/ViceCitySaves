"""One player's Xbox session. Only a fresh download and one approved spare can be used."""

import re
import uuid

from xbox_cloud import backup, uploads, workspaces
from xbox_cloud.common import safe_file, sha, require_gta6


class Stop(Exception):
    """Only these short codes may cross the HTTP boundary."""


def current_account(controller):
    # Re-open the native client to check the current Xbox user. The original
    # authenticated connection remains pinned to the original account.
    broker = controller.broker_for()
    try:
        return broker.state.get("xuid") if broker.state.get("server_profile_verified") else None
    finally:
        broker.close()


def manual(slot):
    return re.fullmatch(r"SARC00(?:0[0-9]|1[0-4])", slot or "") is not None


class XboxSlot:
    def __init__(self, controller, target, *, probe=current_account):
        self.c = controller
        self.probe = probe
        self.account = controller.identity["xuid"]
        self.batch = controller.batch
        self.keys = controller.app.xbox_keys()
        if not self.keys or not self.batch:
            raise Stop("setup_required")
        self._check()
        self.inventory = backup.verify(self.batch)
        if not uploads.same_target(self.inventory["target"], controller.storage.target):
            raise Stop("account_changed")
        self.saves = {}
        for s in controller.saves:
            name = s["slot"]
            if not (manual(name) or name == "SARC0015"):
                continue
            if name in self.saves:
                raise Stop("ambiguous_slot")
            self.saves[name] = dict(s)
        if not manual(target) or target not in self.saves:
            raise Stop("spare_required")
        self.target = target
        self.original = self._raw(target)
        self.backup_hash = sha((self.batch / "backup.json").read_bytes())
        _, header = self.c.app.xboxsave.decode(self.original, self.keys)
        if header.autosave or header.slot != target or header.version != self.c.app.xboxsave.XBOX:
            raise Stop("spare_required")
        if self.c.prepare_edits():
            raise Stop("workspace_changed")

    def _check(self):
        c = self.c
        c.require_connection()
        require_gta6(c.storage.target)
        if not self.account or any(
            x != self.account
            for x in (c.identity["xuid"], c.storage.identity.xuid, c.storage.target["xuid"], self.probe(c))
        ):
            raise Stop("account_changed")
        if c.batch != self.batch or (c.transfer or {}).get("status") in (
            "running",
            "finalize_pending",
            "unconfirmed",
        ):
            raise Stop("check_windows")

    def _raw(self, name):
        if name not in self.saves:
            raise Stop("unknown_slot")
        path = self.saves[name]["original"]
        raw = safe_file(self.batch, path).read_bytes()
        if sha(raw) != self.inventory["files"][path]["sha256"]:
            raise Stop("workspace_changed")
        return raw

    def details(self):
        self._check()
        return {
            "tag": self.c.identity["gamertag"],
            "target": self.target,
            "saves": [
                {k: s[k] for k in ("slot", "title", "savedAt", "percent")} for s in self.saves.values()
            ],
        }

    def download(self, name):
        self._check()
        data, h = self.c.app.xboxsave.decode(self._raw(name), self.keys)
        if h.slot != name or h.version != self.c.app.xboxsave.XBOX:
            raise Stop("unknown_slot")
        self.c.app.validate_recovery(data)
        return data

    def send(self, data, progress):
        c = self.c
        self._check()
        X = c.app.xboxsave
        old, _ = X.decode(self.original, self.keys)
        try:
            c.app.validate_recovery(data, template=old)
        except Exception:
            raise Stop("invalid_save") from None
        if old == data:
            raise Stop("unchanged")
        s = self.saves[self.target]
        if (
            self._raw(self.target) != self.original
            or sha((self.batch / "backup.json").read_bytes()) != self.backup_hash
        ):
            raise Stop("workspace_changed")
        # Use the same conversion as Operations > Put it in this slot, including
        # the destination's header. Verify the whole story before staging.
        raw = c.app.platforms.make_asav(data, self.keys, self.target, X.XBOX, template=self.original)
        checked, h = X.decode(raw, self.keys)
        if checked != data or h.slot != self.target or h.autosave or not h.checksum_ok:
            raise Stop("invalid_save")
        op = uuid.uuid4().hex
        directory = c.root / "transfers" / op
        # Keep all staged changes out of the desktop editor's active workspace.
        staging = workspaces.copy_workspace(self.batch, c.root / "phone" / op)
        safe_file(staging, s["dataPath"]).write_bytes(raw)
        safe_file(staging, s["headerPath"]).write_bytes(X.save_game_header(raw))
        uploads.prepare(staging, [s["container"]], "edited", directory)
        plan, _ = uploads.validate_plan(directory)
        expected = {X.BLOB_DATA: sha(raw), X.BLOB_HEADER: sha(X.save_game_header(raw))}
        if (
            [p["name"] for p in plan["containers"]] != [s["container"]]
            or any(expected.get(f["name"]) != f["sha256"] for f in plan["containers"][0]["changes"])
            or plan["backup_sha256"] != self.backup_hash
        ):
            raise Stop("workspace_changed")
        self._check()
        # The existing engine checks the account, takes the cloud lock, makes a
        # fresh backup, compares revisions, writes and verifies after release.
        journal = uploads.execute(
            c.storage, directory, directory / "after-upload", progress=progress, wait=c.lock_wait
        )
        if not (
            journal.get("cloud_verified")
            and journal.get("release_confirmed")
            and not journal.get("lock_release_failed")
            and journal.get("verifiedAt")
        ):
            raise Stop("check_windows")
        return {"verifiedAt": journal["verifiedAt"], "slot": self.target, "consoleLoaded": False}
