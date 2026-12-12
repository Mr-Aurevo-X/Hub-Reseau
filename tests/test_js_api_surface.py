# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""The page may only reach the methods it needs: nothing else of the admin process."""
from __future__ import annotations

import inspect
import json
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "backend", ROOT / "backend" / "tools"):
    sys.path.insert(0, str(p))

webview_util = pytest.importorskip("webview.util")

from bridge import Api  # noqa: E402
from js_api_guard import PYWEBVIEW_BRIDGE_CALLS, exposed_methods, install_bridge_guard  # noqa: E402

SUB_APIS = {"dashboard", "netadmin", "netmap", "roadway", "wifikey"}

# Every method the UI calls, and nothing more. Adding one here is a security review.
EXPECTED = {
    # hub
    "check_latest_release", "copy_crypto_address", "get_about_local_paths", "get_app_version",
    "get_suite_accent", "get_suite_language", "get_suite_settings", "get_update_check_pref",
    "get_window_bounds", "list_crypto_donations", "open_release_page", "open_support_url",
    "set_suite_language", "set_update_check_pref", "set_window_bounds", "set_window_title",
    "window_close", "window_minimize", "window_start_drag", "window_start_resize",
    "window_toggle_maximize",
    # dashboard
    "dashboard.get_kpis", "dashboard.get_metrics_url", "dashboard.list_modules",
    # netadmin
    "netadmin.flush_dns", "netadmin.get_current_dns", "netadmin.list_dns_presets",
    "netadmin.list_profiles", "netadmin.list_rules", "netadmin.load_profile",
    "netadmin.prepare_action", "netadmin.read_hosts", "netadmin.reset_ip",
    "netadmin.reset_winsock", "netadmin.resolve_host", "netadmin.save_profile",
    "netadmin.set_dns_custom", "netadmin.set_dns_preset", "netadmin.set_rule_enabled",
    "netadmin.write_hosts",
    # netmap
    "netmap.check_port", "netmap.clear_user_env_proxy", "netmap.export_csv",
    "netmap.list_connections", "netmap.list_shares", "netmap.open_path",
    "netmap.prepare_action", "netmap.read_proxies", "netmap.run_ping_trace",
    "netmap.set_user_env_proxy", "netmap.tcp_probe",
    # roadway
    "roadway.answer_question", "roadway.block_remote", "roadway.clear_alerts",
    "roadway.export_alerts", "roadway.export_snapshot", "roadway.geo_status",
    "roadway.get_alert_settings", "roadway.get_blocklist", "roadway.get_monitor_status",
    "roadway.get_reputation_settings", "roadway.get_rules", "roadway.get_snapshot",
    "roadway.get_startup", "roadway.kill_process", "roadway.list_alerts", "roadway.list_dns",
    "roadway.list_questions", "roadway.list_trust", "roadway.lookup_reputation",
    "roadway.mute_rule", "roadway.open_data_dir", "roadway.open_process_folder",
    "roadway.prepare_action", "roadway.refresh_dns", "roadway.remove_trust",
    "roadway.save_rules", "roadway.set_abuseipdb_key", "roadway.set_blocklist",
    "roadway.set_reputation_enabled", "roadway.set_startup", "roadway.set_toasts",
    "roadway.start_learn", "roadway.start_monitor", "roadway.stop_learn",
    "roadway.stop_monitor", "roadway.trust_status",
    # wifikey
    "wifikey.get_key", "wifikey.list_profiles", "wifikey.prepare_get_key",
}


def _pywebview_listing(api: object) -> set[str]:
    """Names pywebview itself puts in window.pywebview.api for this object."""
    sent: list[str] = []
    loaded = threading.Event()
    window = SimpleNamespace(
        _js_api=api,
        _functions={},
        _expose_lock=threading.Lock(),
        events=SimpleNamespace(
            before_load=threading.Event(), _pywebviewready=threading.Event(), loaded=loaded
        ),
        run_js=sent.append,
    )
    original = webview_util.load_js_files
    webview_util.load_js_files = lambda _w, _p: ("", "%(functions)s")
    try:
        webview_util.inject_pywebview("edgechromium", window)
        assert loaded.wait(10)
    finally:
        webview_util.load_js_files = original
    return {item["func"] for item in json.loads(sent[-1])}


def test_page_sees_only_the_expected_methods() -> None:
    api = Api()
    assert exposed_methods(api) == EXPECTED
    assert _pywebview_listing(api) == EXPECTED


def test_public_attributes_are_methods_or_sub_apis() -> None:
    api = Api()
    objects = [("", api)] + [(name, getattr(api, name)) for name in sorted(SUB_APIS)]
    for prefix, obj in objects:
        for name in dir(obj):
            if name.startswith("_"):
                continue
            attr = getattr(obj, name)
            where = f"{prefix}.{name}" if prefix else name
            assert inspect.ismethod(attr) or (not prefix and name in SUB_APIS), where


def test_bridge_refuses_names_that_are_not_listed(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def fake_bridge(_window, func_name, _param, _value_id):
        calls.append(func_name)

    monkeypatch.setattr(webview_util, "js_bridge_call", fake_bridge)
    install_bridge_guard(Api())
    bridge = webview_util.js_bridge_call
    for name in (
        "_x.y",
        "__class__",
        "not_a_method",
        "netadmin.not_a_method",
        "_window.load_url",
        "_window.evaluate_js",
        "netadmin._confirm.issue",
        "__init__.__globals__.get",
        "netadmin._ACTIONS.index",
        "roadway._trust.add_trust",
        "set_window",
        "get_app_version.__self__._window.destroy",
        None,
    ):
        bridge(None, name, [], "1")
    assert calls == []
    for name in (*sorted(EXPECTED), *sorted(PYWEBVIEW_BRIDGE_CALLS)):
        bridge(None, name, [], "1")
    assert calls == [*sorted(EXPECTED), *sorted(PYWEBVIEW_BRIDGE_CALLS)]
