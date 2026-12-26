# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Elevated, the hub writes nothing in a folder the user can change.

Its own files go to the protected Data\\<SID> folder (admin_folders); files of the
user are only read, without following a link; data an older version left in
%LOCALAPPDATA% is copied there once (legacy_data).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows folders and links")

import admin_folders as af  # noqa: E402


def _junction(link: Path, target: Path) -> None:
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, check=False)
    if made.returncode != 0:
        pytest.skip("junction not available")


def _snapshot(*roots: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            for d in dirnames:
                out[os.path.join(dirpath, d)] = "dir"
            for f in filenames:
                p = Path(dirpath, f)
                out[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


@pytest.fixture
def elevated(tmp_path, monkeypatch):
    """An elevated hub: user folders under tmp_path, protected folder = tmp_path/Data."""
    local, roaming, temp, data = (tmp_path / n for n in ("Local", "Roaming", "Temp", "Data"))
    for d in (local, roaming, temp, data):
        d.mkdir()
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    monkeypatch.setenv("APPDATA", str(roaming))
    monkeypatch.setenv("TEMP", str(temp))
    monkeypatch.setenv("TMP", str(temp))
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    monkeypatch.setattr(af, "is_elevated", lambda: True)
    monkeypatch.setattr(af, "_data_root", data)
    return local, roaming, temp, data


def _seed_legacy(local: Path) -> None:
    base = local / "Mr-Aurevo-X"
    (base / "RoadWay-X").mkdir(parents=True)
    (base / "hosts-profiles").mkdir()
    (base / "hosts-backups").mkdir()
    (base / "user-settings.json").write_text(
        json.dumps({"language": "en", "accent": "#123456", "other-app": 1}), encoding="utf-8")
    rw = base / "RoadWay-X"
    (rw / "rules.json").write_text(json.dumps({"beacon": {"enabled": False}}), encoding="utf-8")
    (rw / "trust.json").write_text(json.dumps({"entries": [{"path": "c:\\a.exe", "name": "a.exe"}]}), encoding="utf-8")
    (rw / "blocklist.txt").write_text("bad.example\n", encoding="utf-8")
    (rw / "alerts-history.json").write_text("{not json", encoding="utf-8")
    (rw / "reputation-cache.json").write_text("{}", encoding="utf-8")
    (base / "hosts-profiles" / "work.hosts").write_text("127.0.0.1 a.test\n", encoding="utf-8")
    (base / "hosts-profiles" / "..bad name!.hosts").write_text("x", encoding="utf-8")
    (base / "hosts-backups" / "hosts-1.bak").write_text("old", encoding="utf-8")


def test_elevated_hub_changes_nothing_under_the_user_folders(elevated, monkeypatch):
    local, roaming, temp, data = elevated
    _seed_legacy(local)
    startup = roaming / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    startup.mkdir(parents=True)
    (startup / "RoadWay-X.lnk").write_bytes(b"old shortcut")
    before = _snapshot(local, roaming, temp)

    import exports
    import hub_update
    import legacy_data
    from tools.netadmin import hosts_editor
    from tools.roadway import geoip, tray_util
    from tools.roadway.alerts import AlertStore
    from tools.roadway.heuristics import HeuristicsEngine
    from tools.roadway.reputation import ReputationService
    from tools.roadway.trust import TrustStore

    opened: list[str] = []
    monkeypatch.setattr(exports, "open_unelevated", opened.append)

    report = legacy_data.import_legacy_data()
    assert sorted(report["copied"]) == ["RoadWay-X\\blocklist.txt", "RoadWay-X\\rules.json",
                                        "RoadWay-X\\trust.json", "hosts-profiles\\work.hosts"]
    assert report["refused"] == ["RoadWay-X\\alerts-history.json"]  # not JSON of the right type
    assert not (data / "RoadWay-X" / "reputation-cache.json").exists()
    assert not (data / "hosts-backups").exists()

    settings = hub_update.write_user_settings_merge({"language": "fr"})
    assert settings == {"language": "fr", "accent": "#123456"}  # own file wins, others validated
    assert hub_update.settings_write_path() == data / "user-settings.json"
    assert hub_update.set_github_update_check(False)["ok"] is True

    alerts = AlertStore()
    alerts.set_toasts(False)
    alerts.mute_rule("beacon", True)
    alerts.clear()
    engine = HeuristicsEngine()
    assert engine.get_blocklist()["items"] == ["bad.example"]
    assert engine.set_blocklist(["evil.example"])["ok"] is True
    assert engine.save_rules({})["ok"] is True
    trust = TrustStore()
    assert trust.add_trust(path="C:\\tools\\b.exe", name="b.exe")["ok"] is True
    reputation = ReputationService()
    reputation.set_enabled(False)
    reputation.set_abuseipdb_key("test-key-not-real")
    assert hosts_editor.save_profile("home", "127.0.0.1 b.test\n")["ok"] is True
    assert sorted(hosts_editor.list_profiles()["profiles"]) == ["home", "work"]
    assert hosts_editor.backups_dir() == data / "hosts-backups"
    monkeypatch.setattr(geoip, "_tried", False)
    monkeypatch.setattr(geoip, "_reader", None)
    geoip.status()
    for enabled in (True, False):
        result = tray_util.set_startup(enabled)
        assert result["ok"] is False and result["error"] == tray_util.STARTUP_ELEVATED_ERROR
    saved = exports.save_export(object(), "a,b\n", "traffic-flows.csv", ("All files (*.*)",))
    assert saved["ok"] is True and Path(saved["path"]).parent == data / "exports"
    assert opened == [saved["path"]]
    paths = {e["id"]: e["path"] for e in hub_update.about_local_paths(ROOT, hub_id="reseau")["paths"]}
    assert paths["settings"] == str(data / "user-settings.json")
    assert paths["data-roadway"] == str(data / "RoadWay-X")

    assert _snapshot(local, roaming, temp) == before
    assert (data / "RoadWay-X" / "secrets.json").is_file()
    assert legacy_data.import_legacy_data()["done_before"] is True


def test_exports_keep_only_the_newest(elevated, monkeypatch):
    import exports

    monkeypatch.setattr(exports, "open_unelevated", lambda _p: None)
    folder = af.data_subdir("exports")
    for i in range(exports.KEEP_EXPORTS + 5):
        old = folder / f"traffic-alerts-20260101-0000{i:02d}-0001.json"
        old.write_text("[]", encoding="utf-8")
        os.utime(old, (1_000_000 + i, 1_000_000 + i))
    (folder / "keep-me.txt").write_text("not an export", encoding="utf-8")
    exports.save_export(None, "[]", "traffic-alerts.json", ())
    names = [p.name for p in folder.iterdir()]
    assert len([n for n in names if n.endswith(".json")]) == exports.KEEP_EXPORTS
    assert "keep-me.txt" in names
    assert exports.save_export(None, "x", "../evil.csv", ())["ok"] is False


def test_shared_settings_are_validated_and_read_without_links(elevated, tmp_path):
    import hub_update

    local = elevated[0]
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "user-settings.json").write_text(json.dumps({"language": "en"}), encoding="utf-8")
    _junction(local / "Mr-Aurevo-X", elsewhere)
    try:
        assert hub_update.read_user_settings() == {}  # junction on the way: refused
    finally:
        (local / "Mr-Aurevo-X").rmdir()
    (local / "Mr-Aurevo-X").mkdir()
    (local / "Mr-Aurevo-X" / "user-settings.json").write_text(
        json.dumps({"language": "xx", "accent": "red; x", "checkGithubUpdates": "yes"}), encoding="utf-8")
    assert hub_update.read_user_settings() == {}
    assert hub_update.validate_settings({"language": " EN ", "accent": "#abc", "checkGithubUpdates": False}) == {
        "language": "en", "accent": "#abc", "checkGithubUpdates": False}


def test_not_elevated_settings_keep_other_keys_and_never_erase_a_bad_file(tmp_path, monkeypatch):
    import hub_update

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(af, "is_elevated", lambda: False)
    shared = tmp_path / "Mr-Aurevo-X" / "user-settings.json"
    shared.parent.mkdir()
    shared.write_text(json.dumps({"accent": "#123456", "other-app": {"x": 1}}), encoding="utf-8")
    hub_update.write_user_settings_merge({"language": "en"})
    assert json.loads(shared.read_text(encoding="utf-8")) == {
        "accent": "#123456", "other-app": {"x": 1}, "language": "en"}
    shared.write_text("{broken", encoding="utf-8")
    with pytest.raises(hub_update.SettingsUnreadable):
        hub_update.write_user_settings_merge({"language": "fr"})
    assert shared.read_text(encoding="utf-8") == "{broken"
    shared.write_bytes(b"")  # an empty file holds nothing to lose
    hub_update.write_user_settings_merge({"language": "fr"})
    assert json.loads(shared.read_text(encoding="utf-8")) == {"language": "fr"}
    assert not [p for p in shared.parent.iterdir() if p.suffix == ".tmp"]


def test_legacy_copy_refuses_links_and_keeps_files_already_there(elevated, tmp_path):
    import legacy_data

    local, _roaming, _temp, data = elevated
    base = local / "Mr-Aurevo-X"
    (base / "RoadWay-X").mkdir(parents=True)
    secret = tmp_path / "secret.json"
    secret.write_text(json.dumps({"stolen": True}), encoding="utf-8")
    os.link(secret, base / "RoadWay-X" / "rules.json")  # hard link to another file
    (base / "RoadWay-X" / "trust.json").write_text(json.dumps({"entries": []}), encoding="utf-8")
    (data / "RoadWay-X").mkdir()
    (data / "RoadWay-X" / "trust.json").write_text(json.dumps({"entries": ["mine"]}), encoding="utf-8")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "planted.hosts").write_text("0.0.0.0 x\n", encoding="utf-8")
    _junction(base / "hosts-profiles", elsewhere)
    try:
        report = legacy_data.import_legacy_data()
    finally:
        (base / "hosts-profiles").rmdir()
    assert report["copied"] == []
    assert sorted(report["refused"]) == ["RoadWay-X\\rules.json", "hosts-profiles"]
    assert report["kept"] == ["RoadWay-X\\trust.json"]
    assert json.loads((data / "RoadWay-X" / "trust.json").read_text(encoding="utf-8")) == {"entries": ["mine"]}
    assert not (data / "RoadWay-X" / "rules.json").exists()
    assert not (data / "hosts-profiles").exists()
    assert (data / legacy_data.MARKER).is_file()


class TestReadNoLink:
    def test_plain_missing_big(self, tmp_path):
        (tmp_path / "a").mkdir()
        (tmp_path / "a" / "f.txt").write_bytes(b"hello")
        assert af.read_file_no_link(tmp_path, ("a", "f.txt"), 10) == b"hello"
        assert af.read_file_no_link(tmp_path, ("a", "none.txt"), 10) is None
        assert af.read_file_no_link(tmp_path / "none", ("f.txt",), 10) is None
        with pytest.raises(af.FolderError):
            af.read_file_no_link(tmp_path, ("a", "f.txt"), 4)
        with pytest.raises(af.FolderError):
            af.read_file_no_link(tmp_path, ("..", "f.txt"), 10)

    def test_junction_hard_link_and_symlink_are_refused(self, tmp_path):
        target = tmp_path / "target"
        target.mkdir()
        (target / "f.txt").write_bytes(b"secret")
        _junction(tmp_path / "j", target)
        try:
            with pytest.raises(af.FolderError):
                af.read_file_no_link(tmp_path, ("j", "f.txt"), 100)
            with pytest.raises(af.FolderError):
                af.list_dir_no_link(tmp_path, ("j",))
        finally:
            (tmp_path / "j").rmdir()
        os.link(target / "f.txt", tmp_path / "hard.txt")
        with pytest.raises(af.FolderError):
            af.read_file_no_link(tmp_path, ("hard.txt",), 100)
        try:
            os.symlink(target / "f.txt", tmp_path / "sym.txt")
        except OSError:
            return  # creating symlinks needs developer mode or admin rights
        with pytest.raises(af.FolderError):
            af.read_file_no_link(tmp_path, ("sym.txt",), 100)

    def test_list_dir(self, tmp_path):
        (tmp_path / "d").mkdir()
        (tmp_path / "d" / "x.hosts").write_text("1", encoding="utf-8")
        (tmp_path / "d" / "sub").mkdir()
        assert af.list_dir_no_link(tmp_path, ("d",)) == ["x.hosts"]
        assert af.list_dir_no_link(tmp_path, ("none",)) == []


def test_protected_write_never_opens_a_planted_name(tmp_path, monkeypatch):
    target = tmp_path / "f.json"
    target.write_bytes(b"old")
    monkeypatch.setattr(af.secrets, "token_hex", lambda _n: "fixed")
    planted = tmp_path / f"f.json.{os.getpid()}.fixed.tmp"
    planted.write_bytes(b"planted")
    with pytest.raises(FileExistsError):
        af.write_protected_file(target, b"new")
    assert planted.read_bytes() == b"planted" and target.read_bytes() == b"old"
    planted.unlink()
    af.write_protected_file(target, b"new")
    assert target.read_bytes() == b"new"
    assert [p.name for p in tmp_path.iterdir()] == ["f.json"]


def test_data_folder_rights(tmp_path):
    sid = af.current_user_sid()
    parent = af.PARENT_SDDL + f"(A;OICI;FA;;;{sid})"
    leaf = af.elevated_data_dir(tmp_path, sid, frozenset({sid}), parent, sid)
    try:
        assert leaf == tmp_path / "Mr-Aurevo-X" / "Hub-Reseau" / "Data" / sid
        assert af.dacl_sddl(leaf) == af.DATA_LEAF_SDDL.format(sid=sid)
    finally:
        leaf.rmdir()  # the user may only read the leaf: removed through the parent's rights
    # The user only reads (0x1200a9) the hub's files; other users get nothing.
    assert af.DATA_LEAF_SDDL == "D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;{sid})"
    with pytest.raises(af.FolderError):
        af.data_subdir("..")


# Every place left in the code that creates, writes, replaces or deletes a file or a
# folder, and why it is allowed. A new one fails this test until it is reviewed.
ALLOWED_WRITES = {
    # protected folder (elevated) or %LOCALAPPDATA% (not elevated); exclusive temp + replace;
    # one rename: a folder the user made first, already taken over, is set aside
    "backend/admin_folders.py": 7,
    # exports: elevated -> protected folder (pruned there); dialog and temp file: not elevated only
    "backend/exports.py": 4,
    # shared user-settings.json folder: not elevated only
    "backend/hub_update.py": 1,
    # C:\Windows\System32\drivers\etc\hosts: a folder only administrators can change
    "backend/tools/netadmin/hosts_editor.py": 1,
    # Startup shortcut removal: not elevated only (refused when elevated)
    "backend/tools/roadway/tray_util.py": 1,
    # WebView2 profile in %LOCALAPPDATA%, removed on close: not elevated only
    "host.py": 1,
}
_WRITE = re.compile(r"\.write_text\(|\.write_bytes\(|\.mkdir\(|os\.makedirs\(|os\.replace\(|\.unlink\(|rmtree\("
                    r"|os\.remove\(|mkstemp\(|open\([^)]*['\"][wax]b?['\"]|\.rename\(|shutil\.(copy|move)")


def test_every_write_left_in_the_code_is_reviewed():
    found: dict[str, int] = {}
    for path in [ROOT / "host.py", *sorted((ROOT / "backend").rglob("*.py"))]:
        count = sum(1 for line in path.read_text(encoding="utf-8").splitlines()
                    if _WRITE.search(line) and not line.lstrip().startswith("#"))
        if count:
            found[path.relative_to(ROOT).as_posix()] = count
    assert found == ALLOWED_WRITES


def test_startup_copies_old_data_before_the_api_reads_it():
    text = (ROOT / "host.py").read_text(encoding="utf-8")
    main = text[text.index("def main()"):]
    assert main.index("prepare_admin_data()") < main.index("api = Api()")
    assert "legacy_data.import_legacy_data()" in text
    shutil.which("cmd")  # junction tests use cmd /c mklink


def test_alert_changes_that_cannot_be_saved_are_reported(elevated, monkeypatch):
    from tools.roadway import alerts as alerts_mod

    store = alerts_mod.AlertStore()

    def refuse(*_args, **_kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(alerts_mod.admin_folders, "write_text_file", refuse)
    for result in (store.set_toasts(False), store.mute_rule("beacon", True), store.clear()):
        assert result["ok"] is False
        assert result["error"] == "Alertes non enregistrées"
    # What the app applies stays what is on disk.
    settings = store.get_settings()
    assert settings["toasts_enabled"] is True and settings["muted_rules"] == []
