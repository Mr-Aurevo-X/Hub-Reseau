# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Values from the user, the network or other programs must never run as code."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "backend", ROOT / "backend" / "tools"):
    sys.path.insert(0, str(p))

from ps_args import ps_env, ps_var  # noqa: E402

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="PowerShell on Windows")

# U+2019 closes a single-quoted PowerShell string just like '.
HOSTILE = "x’+(New-Item -ItemType File -Path $env:HUBNET_ARG_MARKER)+’y'; Write-Output injected; '"


@windows_only
@pytest.mark.runs_process("powershell")
def test_value_passed_by_environment_is_not_executed(tmp_path: Path) -> None:
    marker = tmp_path / "pwned.txt"
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", f"Write-Output {ps_var('value')}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        env=ps_env({"value": HOSTILE, "marker": str(marker)}),
    )
    assert proc.returncode == 0
    assert not marker.exists()
    assert "New-Item" in proc.stdout


@windows_only
@pytest.mark.runs_process("powershell")
def test_old_quote_doubling_was_not_enough(tmp_path: Path) -> None:
    """Documents why ps_args exists: doubling ' leaves U+2019 open."""
    marker = tmp_path / "pwned.txt"
    quoted = HOSTILE.replace("'", "''")
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", f"Write-Output '{quoted}'"],
        capture_output=True,
        timeout=60,
        env=ps_env({"marker": str(marker)}),
    )
    assert marker.exists()


def test_ps_env_rejects_bad_names() -> None:
    with pytest.raises(ValueError):
        ps_env({"a b": "x"})
    with pytest.raises(ValueError):
        ps_var("1x")


def test_ps_env_strips_nul() -> None:
    assert ps_env({"v": "a\x00b"})["HUBNET_ARG_V"] == "ab"


def test_dns_server_zone_index_rejected() -> None:
    from netadmin.dns_presets import normalize_dns_server

    assert normalize_dns_server(" 1.1.1.1 ") == "1.1.1.1"
    assert normalize_dns_server("2606:4700:4700::1111") == "2606:4700:4700::1111"
    for bad in ("fe80::1%x';calc;'", "fe80::1%eth0", "1.1.1.1; calc", ""):
        with pytest.raises(ValueError):
            normalize_dns_server(bad)


def test_ping_host_cannot_be_an_option() -> None:
    from netmap.pingtrace import _sanitize_host

    assert _sanitize_host("example.com") == "example.com"
    for bad in ("-t", "-l", "a b", "a;b", "a\nb"):
        with pytest.raises(ValueError):
            _sanitize_host(bad)


def test_block_remote_needs_a_real_ip() -> None:
    from roadway.actions import block_remote

    for bad in ("not-an-ip", "1.2.3.4 action=allow", "fe80::1%eth0", "0.0.0.0"):
        res = block_remote(ip=bad, confirmed=True)
        assert res["ok"] is False and res["error"] == "IP invalide"


def test_resolve_host_rejects_non_hostnames() -> None:
    from netadmin.hosts_editor import resolve_host

    for bad in ("a’b", "a'b", "a b", "http://x"):
        assert resolve_host(bad)["ok"] is False


def test_open_folder_refuses_network_paths() -> None:
    from roadway.actions import open_process_folder

    for bad in ("\\\\server\\share\\app.exe", "//server/share"):
        res = open_process_folder(path=bad)
        assert res["ok"] is False and "réseau" in res["error"]


def test_elevated_hub_ignores_webview2_environment_overrides():
    from security import WEBVIEW2_ENV_OVERRIDES, drop_webview2_overrides

    env = {name: r"C:\Users\someone\evil" for name in WEBVIEW2_ENV_OVERRIDES}
    env["PATH"] = r"C:\Windows\System32"
    dropped = drop_webview2_overrides(env)
    assert sorted(dropped) == sorted(WEBVIEW2_ENV_OVERRIDES)
    assert env == {"PATH": r"C:\Windows\System32"}
    assert "WEBVIEW2_BROWSER_EXECUTABLE_FOLDER" in WEBVIEW2_ENV_OVERRIDES


def test_webview2_profile_folder_follows_the_real_elevation(monkeypatch, tmp_path):
    import admin_folders
    import host

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    protected = tmp_path / "ProgramData" / "Mr-Aurevo-X" / "Hub-Reseau" / "WebView2" / "S-1-5-21-1"
    monkeypatch.setattr(admin_folders, "elevated_profile_dir", lambda: protected)
    assert host.webview_data_dir(True) == protected
    assert host.webview_data_dir(False) == tmp_path / "Local" / "Mr-Aurevo-X" / "Hub-Reseau" / "WebView2"


def test_no_webview2_folder_in_the_program_folder_and_no_de_elevate_flag():
    root = Path(__file__).resolve().parents[1]
    for path in [root / "host.py", *sorted((root / "backend").glob("*.py")), *sorted((root / "installer").glob("*.iss"))]:
        text = path.read_text(encoding="utf-8-sig")
        assert "do-not-de-elevate" not in text, path
        assert "{app}\\WebView2" not in text, path
        assert 'app_dir() / "WebView2"' not in text, path


@windows_only
def test_webview2_environment_goes_through_the_api(monkeypatch):
    from webview.platforms import edgechromium

    from webview2_setup import _no_profile_cleanup, install_webview2_environment

    cls = edgechromium.EdgeChrome
    original_cleanup = cls.clear_user_data
    monkeypatch.setattr(cls, "setup_webview2_environment", cls.setup_webview2_environment)
    monkeypatch.setattr(cls, "clear_user_data", original_cleanup)

    install_webview2_environment(elevated=False)
    assert getattr(cls.setup_webview2_environment, "hub_webview2", False)
    assert cls.clear_user_data is original_cleanup  # not elevated: pywebview still empties it

    install_webview2_environment(elevated=True)
    assert cls.clear_user_data is _no_profile_cleanup  # elevated: the admin process never deletes there


def test_webview2_data_folder_is_removed_after_the_window_closed(tmp_path):
    import host

    data_dir = tmp_path / "WebView2"
    (data_dir / "EBWebView").mkdir(parents=True)
    host.remove_webview_data_dir(data_dir)
    assert not data_dir.exists()


@windows_only
def test_metrics_port_cannot_be_shared_with_another_program():
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from metrics_server import MetricsServer

    other = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    try:
        with pytest.raises(OSError):
            MetricsServer(("127.0.0.1", other.server_address[1]), BaseHTTPRequestHandler)
    finally:
        other.server_close()

    ours = MetricsServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    try:
        with pytest.raises(OSError):
            ThreadingHTTPServer(("127.0.0.1", ours.server_address[1]), BaseHTTPRequestHandler)
    finally:
        ours.server_close()


def test_setup_launches_the_app_as_the_original_user():
    root = Path(__file__).resolve().parents[1] / "installer"
    launches = [
        line
        for iss in sorted(root.glob("*.iss"))
        for line in iss.read_text(encoding="utf-8-sig").splitlines()
        if line.startswith("Filename:") and "postinstall" in line
    ]
    assert launches, "no launch entry after setup"
    for line in launches:
        flags = line.split("Flags:", 1)[1].split()
        assert "runasoriginaluser" in flags and "shellexec" in flags, line
        assert "runascurrentuser" not in flags, line


def test_csv_export_cells_cannot_run_as_formulas():
    """A process name or remote host is text from other programs: a spreadsheet must not
    run it as a formula when the user opens the CSV export."""
    import exports

    row = exports.csv_row(["=cmd|' /C calc'!A0", "+1", "-2+3", "@SUM(A1)", "\tx", "chrome.exe", 443, None, ""])
    assert row[:5] == ["'=cmd|' /C calc'!A0", "'+1", "'-2+3", "'@SUM(A1)", "'\tx"]
    assert row[5:] == ["chrome.exe", 443, None, ""]
