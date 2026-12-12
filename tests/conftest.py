# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Tests never touch the user's real data or the real system.

Every test runs with throwaway user folders (%LOCALAPPDATA%, %APPDATA%, %TEMP%,
the user profile), a throwaway elevated data folder, a fake %ProgramData% in place of
the Windows API answer and a fake hosts file. Starting a program, opening a file with
its app and ending a process are refused, so the firewall, Winsock, DNS, proxy,
Wi-Fi profiles and the Startup folder stay out of reach. Exceptions are explicit:
- ``runs_process("powershell")``: the test may start that program (fixed commands
  whose effects stay in tmp_path);
- ``real_program_data``: the test reads the real %ProgramData% path (read only);
- ``cmd /c mklink /J`` is allowed when both paths are in the throwaway folders.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "backend", ROOT / "backend" / "tools"):
    sys.path.insert(0, str(p))

import admin_folders  # noqa: E402
import netadmin.hosts_editor  # noqa: E402, F401  (both import paths are used by the tests)
import tools.netadmin.hosts_editor  # noqa: E402, F401

REAL_HOSTS = Path(r"C:\Windows\System32\drivers\etc\hosts")


class RefusedInTests(RuntimeError):
    """An action on the real system or the user's real data, refused by the test guard."""


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "runs_process(*names): the test may start these programs")
    config.addinivalue_line("markers", "real_program_data: the test reads the real %ProgramData% path")


def _inside(path: str, root: Path) -> bool:
    try:
        Path(path).resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _program(args) -> list[str]:
    return [str(a) for a in args] if isinstance(args, (list, tuple)) else [str(args)]


@pytest.fixture(autouse=True)
def _no_real_user_data(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory,
                       monkeypatch: pytest.MonkeyPatch) -> Path:
    base = tmp_path_factory.getbasetemp()
    box = tmp_path_factory.mktemp("user-sandbox")
    for name in ("Local", "Roaming", "Temp", "Profile", "ProgramData", "Data"):
        (box / name).mkdir()
    monkeypatch.setenv("LOCALAPPDATA", str(box / "Local"))
    monkeypatch.setenv("APPDATA", str(box / "Roaming"))
    monkeypatch.setenv("TEMP", str(box / "Temp"))
    monkeypatch.setenv("TMP", str(box / "Temp"))
    monkeypatch.setenv("USERPROFILE", str(box / "Profile"))
    monkeypatch.setenv("ProgramData", str(box / "ProgramData"))
    monkeypatch.setattr(tempfile, "tempdir", str(box / "Temp"))

    monkeypatch.setattr(admin_folders, "is_elevated", lambda: False)
    monkeypatch.setattr(admin_folders, "_data_root", box / "Data")
    if request.node.get_closest_marker("real_program_data") is None:
        monkeypatch.setattr(admin_folders, "program_data", lambda: box / "ProgramData")

    fake_hosts = box / "hosts"
    fake_hosts.write_text("127.0.0.1 localhost\n", encoding="utf-8")
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").endswith("hosts_editor") and hasattr(module, "HOSTS_PATH"):
            monkeypatch.setattr(module, "HOSTS_PATH", fake_hosts)

    marker = request.node.get_closest_marker("runs_process")
    allowed = {str(n).lower() for n in marker.args} if marker else set()
    original = subprocess.Popen._execute_child

    def guarded(self, args, *rest, **kwargs):
        argv = _program(args)
        name = Path(argv[0].strip('"')).stem.lower() if argv and argv[0] else ""
        junction = (name == "cmd" and [a.lower() for a in argv[1:4]] == ["/c", "mklink", "/j"]
                    and len(argv) == 6 and all(_inside(a, base) for a in argv[4:6]))
        if not junction and name not in allowed:
            raise RefusedInTests(f"process refused in tests: {argv[:3]}")
        return original(self, args, *rest, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "_execute_child", guarded)

    def refuse(*args, **_kwargs):
        raise RefusedInTests(f"refused in tests: {args[:1]}")

    if hasattr(os, "startfile"):
        monkeypatch.setattr(os, "startfile", refuse)
    monkeypatch.setattr(os, "system", refuse)
    monkeypatch.setattr(os, "kill", refuse)
    try:
        import psutil
    except ImportError:
        pass
    else:
        for method in ("terminate", "kill", "suspend", "resume"):
            monkeypatch.setattr(psutil.Process, method, refuse)
    return box
