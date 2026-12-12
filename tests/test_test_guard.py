# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""The guard of conftest.py: no test reaches the user's real data or the real system."""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import pytest

import admin_folders
from conftest import REAL_HOSTS, RefusedInTests


def test_user_folders_are_throwaway(_no_real_user_data: Path) -> None:
    box = _no_real_user_data
    for name in ("LOCALAPPDATA", "APPDATA", "TEMP", "TMP", "USERPROFILE"):
        assert Path(os.environ[name]).is_relative_to(box), name
    assert Path.home().is_relative_to(box)
    assert Path(tempfile.gettempdir()).is_relative_to(box)
    assert admin_folders.local_appdata().is_relative_to(box)
    assert admin_folders.hub_data_root().is_relative_to(box)
    assert admin_folders.program_data().is_relative_to(box)
    admin_folders.is_elevated = lambda: True  # restored by the fixture
    assert admin_folders.hub_data_root().is_relative_to(box)


def test_hosts_file_is_fake() -> None:
    from netadmin import hosts_editor as a
    from tools.netadmin import hosts_editor as b

    for module in (a, b):
        assert module.HOSTS_PATH != REAL_HOSTS
        assert module.read_hosts()["ok"] is True
        assert "localhost" in module.HOSTS_PATH.read_text(encoding="utf-8")


# Each command below is read only or fails by itself: if the guard ever broke, the test
# would fail without changing anything.
@pytest.mark.parametrize("argv", [
    ["netsh", "interface", "show", "interface"],
    [r"C:\Windows\System32\netsh.exe", "advfirewall", "show", "currentprofile"],
    ["ipconfig"],
    ["powershell", "-NoProfile", "-Command", "Write-Output x"],
    ["cmd", "/c", "mklink", "/J", r"C:\hub-reseau-test-missing\link", r"C:\hub-reseau-test-missing\target"],
])
def test_processes_are_refused(argv: list[str]) -> None:
    with pytest.raises(RefusedInTests):
        subprocess.run(argv, capture_output=True, check=False)


def test_opening_and_ending_processes_are_refused(_no_real_user_data: Path) -> None:
    with pytest.raises(RefusedInTests):
        os.startfile(str(_no_real_user_data / "missing.txt"))  # type: ignore[attr-defined]
    with pytest.raises(RefusedInTests):
        os.kill(0x7FFFFFF0, 9)  # no such process
    psutil = pytest.importorskip("psutil")
    with pytest.raises(RefusedInTests):
        psutil.Process.terminate(None)
