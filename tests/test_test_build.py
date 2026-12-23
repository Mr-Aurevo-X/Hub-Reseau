# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""The "(Test)" variant installed next to the public hub (backend/test_build.py).

Each case runs in its own Python, not elevated, with throwaway user folders: the names
are chosen once, when the modules load.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

PROBE = r"""
import json, sys
from pathlib import Path
root, exe, frozen = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] == "1"
sys.path[:0] = [str(root), str(root / "backend")]
if frozen:
    sys.frozen, sys.executable = True, str(exe)
import admin_folders, hub_update, test_build
admin_folders.is_elevated = lambda: False
from backend import bridge

class Window:
    title = ""
    def set_title(self, title): self.title = title

copied = []
data = exe.parent / "data"
data.mkdir()
import legacy_data
admin_folders.read_file_no_link = lambda base, parts, limit: copied.append(parts)
admin_folders.list_dir_no_link = lambda base, parts: []
legacy_data.import_legacy_data(data, data)
hub_update.read_user_settings = lambda: {}
api = bridge.Api()
api._window = Window()
answer = api.set_window_title("PC Command | Network [v9]")
print(json.dumps({
    "test": test_build.is_test_build(), "folders": [admin_folders.APP_FOLDERS[1], admin_folders.DATA_FOLDERS[1]], "title": bridge.HUB_TITLE,
    "copied": len(copied), "updates": hub_update.is_github_update_check_enabled(),
    "window": api._window.title, "answer": answer["title"],
}))
"""


def probe(tmp_path: Path, *, frozen: bool, marker: bool) -> dict:
    exe = tmp_path / "Launch-Hub-Reseau.exe"
    exe.write_bytes(b"")
    if marker:
        (tmp_path / "test-build.json").write_text('{"app":"Hub-Reseau","version":"9"}', encoding="utf-8")
    env = dict(os.environ)
    for name in ("LOCALAPPDATA", "APPDATA", "TEMP", "TMP", "USERPROFILE", "ProgramData"):
        (tmp_path / name).mkdir()
        env[name] = str(tmp_path / name)
    r = subprocess.run([sys.executable, "-c", PROBE, str(ROOT), str(exe), "1" if frozen else "0"],
                       capture_output=True, text=True, check=False, cwd=tmp_path, env=env, stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.mark.runs_process("python")
@pytest.mark.parametrize(("frozen", "marker"), [(True, False), (False, True)],
                         ids=["public hub", "marker without the packaged exe"])
def test_public_hub_is_unchanged(tmp_path: Path, frozen: bool, marker: bool) -> None:
    got = probe(tmp_path, frozen=frozen, marker=marker)
    assert not got["test"]
    assert set(got["folders"]) == {"Hub-Reseau"}
    assert got["title"] == "PC Command | Network"
    assert got["window"] == "PC Command | Network [v9]"
    assert got["updates"]
    assert got["copied"] > 0


@pytest.mark.runs_process("python")
def test_variant_keeps_apart(tmp_path: Path) -> None:
    got = probe(tmp_path, frozen=True, marker=True)
    assert got["test"]
    assert set(got["folders"]) == {"Hub-Reseau (Test)"}
    assert got["title"] == "PC Command | Network (Test)"
    assert got["window"] == "PC Command | Network [v9] (Test)"
    assert got["answer"] == got["window"], "the page shows the title the hub answers"
    assert not got["updates"], "no update offered to a test version"
    assert got["copied"] == 0, "data of the public hub is not taken over"


def test_ids_differ_and_public_id_is_the_permanent_one() -> None:
    cfg = json.loads((ROOT / "installer" / "installer.json").read_text(encoding="utf-8-sig"))
    assert cfg["appId"] == "90454359-EEBA-4248-948A-7FC35870D426"
    assert cfg["testAppId"] == "662B8F17-7544-4B78-BA2E-96C9C20D38D8"
    assert cfg["testAppId"] != cfg["appId"]
