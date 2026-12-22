# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Alert store + optional Windows balloon notifications."""
from __future__ import annotations

import json
import subprocess
import threading
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import Any

import admin_folders
from ps_args import ps_env, ps_var
from security import PS_PRELUDE, powershell_exe


def data_dir() -> Path:
    """Traffic's files: %LOCALAPPDATA%, or the protected folder when elevated (admin_folders)."""
    return admin_folders.data_subdir("RoadWay-X")


_NOT_SAVED = {"ok": False, "error": "Alertes non enregistrées"}


class AlertStore:
    def __init__(self, max_items: int = 500, language: Callable[[], str] | None = None) -> None:
        self._items: deque[dict[str, Any]] = deque(maxlen=max(50, max_items))
        self._muted_rules: set[str] = set()
        self._toasts_enabled = True
        self._language = language
        self._lock = threading.Lock()
        self._load()

    def _settings_path(self) -> Path:
        return data_dir() / "alert-settings.json"

    def _history_path(self) -> Path:
        return data_dir() / "alerts-history.json"

    def _load(self) -> None:
        sp = self._settings_path()
        if sp.is_file():
            try:
                data = json.loads(sp.read_text(encoding="utf-8-sig"))
                muted = data.get("muted_rules") or []
                if isinstance(muted, list):
                    self._muted_rules = {str(x) for x in muted}
                self._toasts_enabled = bool(data.get("toasts_enabled", True))
            except (OSError, json.JSONDecodeError, TypeError):
                pass
        hp = self._history_path()
        if hp.is_file():
            try:
                data = json.loads(hp.read_text(encoding="utf-8-sig"))
                if isinstance(data, list):
                    for item in data[-400:]:
                        if isinstance(item, dict):
                            self._items.append(item)
            except (OSError, json.JSONDecodeError, TypeError):
                pass

    def _persist_settings(self) -> bool:
        try:
            settings = {"muted_rules": sorted(self._muted_rules), "toasts_enabled": self._toasts_enabled}
            admin_folders.write_text_file(self._settings_path(), json.dumps(settings, indent=2, ensure_ascii=False))
        except OSError:
            return False
        return True

    def _persist_history(self) -> bool:
        try:
            admin_folders.write_text_file(self._history_path(), json.dumps(list(self._items), indent=2, ensure_ascii=False))
        except OSError:
            return False
        return True

    def ingest(self, alerts: list[dict[str, Any]]) -> list[dict[str, Any]]:
        accepted: list[dict[str, Any]] = []
        with self._lock:
            for raw in alerts:
                if not isinstance(raw, dict):
                    continue
                rule = str(raw.get("rule") or "")
                if rule in self._muted_rules:
                    continue
                item = dict(raw)
                item.setdefault("ts", time.time())
                item.setdefault("id", f"a-{int(item['ts'] * 1000)}")
                self._items.appendleft(item)
                accepted.append(item)
            if accepted:
                self._persist_history()
        for item in accepted:
            if self._toasts_enabled and item.get("severity") in ("warn", "high"):
                self._toast(item)
        return accepted

    def list_alerts(self, limit: int = 100) -> dict[str, Any]:
        with self._lock:
            items = list(self._items)[: max(1, min(int(limit or 100), 500))]
            return {
                "ok": True,
                "alerts": items,
                "count": len(self._items),
                "muted_rules": sorted(self._muted_rules),
                "toasts_enabled": self._toasts_enabled,
            }

    def clear(self) -> dict[str, Any]:
        with self._lock:
            self._items.clear()
            saved = self._persist_history()
        return {"ok": True} if saved else dict(_NOT_SAVED)

    def mute_rule(self, rule: str, muted: bool = True) -> dict[str, Any]:
        rule_n = str(rule or "").strip()
        if not rule_n:
            return {"ok": False, "error": "rule vide"}
        with self._lock:
            before = set(self._muted_rules)
            if muted:
                self._muted_rules.add(rule_n)
            else:
                self._muted_rules.discard(rule_n)
            saved = self._persist_settings()
            if not saved:
                self._muted_rules = before
        if not saved:
            return dict(_NOT_SAVED)
        return {"ok": True, "muted_rules": sorted(self._muted_rules)}

    def set_toasts(self, enabled: bool = True) -> dict[str, Any]:
        with self._lock:
            before = self._toasts_enabled
            self._toasts_enabled = bool(enabled)
            saved = self._persist_settings()
            if not saved:
                self._toasts_enabled = before
        if not saved:
            return dict(_NOT_SAVED)
        return {"ok": True, "toasts_enabled": self._toasts_enabled}

    def get_settings(self) -> dict[str, Any]:
        return {
            "ok": True,
            "muted_rules": sorted(self._muted_rules),
            "toasts_enabled": self._toasts_enabled,
        }

    def _toast(self, item: dict[str, Any]) -> None:
        title = "Traffic"
        sev = str(item.get("severity") or "info").upper()
        if self._language is not None and self._language() == "en":
            subject = " → ".join(str(x) for x in (item.get("name"), item.get("remote")) if x)
            label = str(item.get("label_en") or "Alert")
            detail = f"{label}: {subject}" if subject else label
        else:
            detail = str(item.get("detail") or item.get("label_fr") or "Alerte")
        # Process and host names end up in the detail: never paste them into the script.
        toast_args = {"title": f"{title} [{sev}]", "detail": detail[:180]}

        def worker() -> None:
            script = (
                "Add-Type -AssemblyName System.Windows.Forms; "
                "Add-Type -AssemblyName System.Drawing; "
                "$n = New-Object System.Windows.Forms.NotifyIcon; "
                "$n.Icon = [System.Drawing.SystemIcons]::Warning; "
                f"$n.BalloonTipTitle = {ps_var('title')}; "
                f"$n.BalloonTipText = {ps_var('detail')}; "
                "$n.Visible = $true; "
                "$n.ShowBalloonTip(3500); "
                "Start-Sleep -Milliseconds 4000; "
                "$n.Dispose()"
            )
            try:
                subprocess.Popen(
                    [
                        powershell_exe(),
                        "-NoProfile",
                        "-WindowStyle",
                        "Hidden",
                        "-Command",
                        PS_PRELUDE + script,
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    env=ps_env(toast_args),
                )
            except OSError:
                pass

        threading.Thread(target=worker, daemon=True).start()
