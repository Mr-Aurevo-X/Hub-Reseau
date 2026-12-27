# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Serious actions of this Hub: each one also needs a Yes in a Windows box (native_confirm.py).

Only the actions of ``DESCRIBERS`` show the box; the others keep the page's question alone.
"""
from __future__ import annotations

import ctypes
import winreg
from typing import Any

import psutil

import test_build
from native_confirm import NativeConfirmGate, Request
from tools.netadmin import dns_presets, hosts_editor
from window_chrome import window_hwnd

_FIREWALL_RULES = r"SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy\FirewallRules"


def resolve_suite_language() -> str:
    from api_roadway import resolve_suite_language as resolve  # api_roadway imports this module

    return resolve()


def _say(fr: str, en: str) -> str:
    return en if resolve_suite_language() == "en" else fr


def _process(pid: int) -> tuple[str, float | None]:
    """Text and start time of a process: a PID given again to another one is noticed."""
    try:
        p = psutil.Process(pid)
        with p.oneshot():
            name, started = p.name(), p.create_time()
            try:
                exe = p.exe()
            except psutil.Error:
                exe = ""
    except psutil.Error:
        return f"PID {pid}", None
    return f"{name} (PID {pid}){' - ' + exe if exe else ''}", started


def _kill(payload: Any) -> Request:
    text, started = _process(int(payload["pid"]))
    return Request(_say("Arrêter ce programme ?", "Stop this program?"), (text,), started)


def _block(payload: Any) -> Request:
    port = int(payload["port"])
    return Request(
        _say("Bloquer cette adresse dans le pare-feu ?", "Block this address in the firewall?"),
        (f"{payload['ip']}{f' - port {port}' if port > 0 else ''}",),
    )


def _entries(text: str) -> list[str]:
    lines = (" ".join(line.split("#", 1)[0].split()) for line in text.splitlines())
    return list(dict.fromkeys(line for line in lines if line))


def _hosts(payload: Any) -> Request:
    now = _entries(str(hosts_editor.read_hosts().get("text") or ""))
    new = _entries(str(payload["text"]))
    changes = [f"+ {line}" for line in new if line not in now] + [f"- {line}" for line in now if line not in new]
    return Request(
        _say("Modifier le fichier hosts de Windows ?", "Change the Windows hosts file?"),
        tuple(changes) or (_say("Aucune adresse ajoutée ni retirée", "No address added or removed"),),
    )


def _dns_question() -> str:
    return _say("Changer les serveurs DNS de ce PC ?", "Change the DNS servers of this PC?")


def _dns_preset(payload: Any) -> Request:
    wanted = str(payload["preset_id"]).strip().lower()
    for preset in dns_presets.DNS_PRESETS:
        if preset["id"] == wanted:
            servers = ", ".join(preset["servers"])
            name = preset["name"] if servers else _say("Automatique (DHCP)", "Automatic (DHCP)")
            return Request(_dns_question(), (f"{name}{': ' + servers if servers else ''}",))
    return Request(_dns_question(), (wanted,))


def _dns_custom(payload: Any) -> Request:
    return Request(_dns_question(), tuple(s for s in (payload["primary"], payload["secondary"]) if s))


def _rule_details(name: str) -> list[str]:
    """Readable name and program of a firewall rule, from the registry (its id is often a GUID)."""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _FIREWALL_RULES) as key:
            raw = str(winreg.QueryValueEx(key, name)[0])
    except OSError:
        return []
    fields = dict(part.split("=", 1) for part in raw.split("|") if "=" in part)
    shown = fields.get("Name", "")
    if shown.startswith("@"):
        buf = ctypes.create_unicode_buffer(512)
        if ctypes.windll.shlwapi.SHLoadIndirectString(shown, buf, len(buf), None) == 0:
            shown = buf.value
    return [text for text in (shown, fields.get("App", "")) if text]


def _rule(payload: Any) -> Request:
    name = str(payload["name"]).strip()
    if any(c in name for c in "*?["):  # Set-NetFirewallRule -Name takes wildcards
        details = [_say("Toutes les règles qui correspondent à : ", "Every rule that matches: ") + name]
    else:
        details = [*_rule_details(name), name]
    question = (
        _say("Activer cette règle du pare-feu ?", "Turn on this firewall rule?") if payload["enabled"]
        else _say("Désactiver cette règle du pare-feu ?", "Turn off this firewall rule?")
    )
    return Request(question, tuple(dict.fromkeys(details)))


def _wifi_key(payload: Any) -> Request:
    return Request(_say("Afficher la clé de ce réseau Wi-Fi ?", "Show the key of this Wi-Fi network?"), (str(payload),))


DESCRIBERS = {
    "kill_process": _kill,
    "block_remote": _block,
    "write_hosts": _hosts,
    "set_dns_preset": _dns_preset,
    "set_dns_custom": _dns_custom,
    "set_rule_enabled": _rule,
    "get_key": _wifi_key,
}


def gate(api: Any) -> NativeConfirmGate:
    """``api`` holds the pywebview window (``_window``) that owns the box."""
    return NativeConfirmGate(
        DESCRIBERS,
        title=test_build.label("PC Command | Network"),
        language=resolve_suite_language,
        owner=lambda: window_hwnd(getattr(api, "_window", None)),
        ttl_seconds=90.0,
    )
