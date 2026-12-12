# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

# Hosts-file domain checks and host-side confirmation tokens.
from __future__ import annotations

import ctypes
import hashlib
import hmac
import os
import re
import secrets
import subprocess
import time
from typing import Any

_DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*$"
)

# Never allow blocking these via hosts (would break the machine / updates)
_PROTECTED_DOMAINS = {
    "localhost",
    "local",
    "microsoft.com",
    "www.microsoft.com",
    "windowsupdate.com",
    "update.microsoft.com",
    "download.microsoft.com",
    "office.com",
    "live.com",
    "login.microsoftonline.com",
    "github.com",
    "githubusercontent.com",
}

def sanitize_domains(domains: list, max_count: int = 50) -> tuple[list[str], list[str]]:
    """Return (accepted, rejected_reasons)."""
    ok: list[str] = []
    bad: list[str] = []
    for raw in domains or []:
        d = str(raw).strip().lower().rstrip(".")
        if not d:
            continue
        if "://" in d or "/" in d or "\\" in d or " " in d:
            bad.append(f"{d}: path/url rejected")
            continue
        if d.startswith("."):
            d = d[1:]
        if d in _PROTECTED_DOMAINS or any(d.endswith("." + p) for p in _PROTECTED_DOMAINS):
            bad.append(f"{d}: protected domain")
            continue
        if not _DOMAIN_RE.match(d):
            bad.append(f"{d}: invalid hostname")
            continue
        if d not in ok:
            ok.append(d)
        if len(ok) >= max_count:
            break
    return ok, bad

class ConfirmGate:
    """Short-lived host-side confirmation tokens (UI confirm alone is not enough)."""

    def __init__(self, ttl_seconds: float = 60.0) -> None:
        self._ttl = float(ttl_seconds)
        self._secret = secrets.token_bytes(32)
        self._pending: dict[str, tuple[str, str, float]] = {}

    @staticmethod
    def _canonical_payload(payload: Any) -> Any:
        """Normalize pywebview / dict / list payloads for stable digests."""
        if payload is None:
            return None
        if isinstance(payload, (str, int, float, bool)):
            return payload
        if isinstance(payload, (list, tuple)):
            return [ConfirmGate._canonical_payload(x) for x in payload]
        if isinstance(payload, dict):
            return {
                str(k): ConfirmGate._canonical_payload(payload[k])
                for k in sorted(payload.keys(), key=lambda x: str(x))
            }
        # pywebview / Mapping-like objects
        try:
            items = dict(payload)  # type: ignore[arg-type]
            return ConfirmGate._canonical_payload(items)
        except Exception:
            return repr(payload)

    @staticmethod
    def _payload_digest(payload: Any) -> str:
        # Canonical JSON (sorted keys) — repr() broke ConfirmGate when key order
        # or list/tuple differed between prepare_action and start_action (pywebview).
        import json

        try:
            raw = json.dumps(
                ConfirmGate._canonical_payload(payload),
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
                default=str,
            ).encode("utf-8", errors="replace")
        except Exception:
            raw = repr(payload).encode("utf-8", errors="replace")
        return hashlib.sha256(raw).hexdigest()

    def prepare(self, action: str, payload: Any = None) -> str:
        action_key = str(action or "").strip()
        if not action_key:
            raise ValueError("empty action")
        digest = self._payload_digest(payload)
        nonce = secrets.token_hex(16)
        sig = hmac.new(
            self._secret,
            f"{action_key}|{digest}|{nonce}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        token = f"{nonce}.{sig}"
        self._pending[token] = (action_key, digest, time.monotonic() + self._ttl)
        return token

    def consume(self, token: str, action: str, payload: Any = None) -> bool:
        tok = str(token or "").strip()
        entry = self._pending.pop(tok, None)
        if entry is None:
            return False
        action_key, digest, expires = entry
        if time.monotonic() > expires:
            return False
        if action_key != str(action or "").strip():
            return False
        if digest != self._payload_digest(payload):
            return False
        expected = tok.split(".", 1)
        if len(expected) != 2:
            return False
        nonce, sig = expected
        want = hmac.new(
            self._secret,
            f"{action_key}|{digest}|{nonce}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(sig, want)


def system32() -> str:
    """Windows' System32 folder, asked from Windows (not from environment variables)."""
    buf = ctypes.create_unicode_buffer(260)
    try:
        n = ctypes.windll.kernel32.GetSystemDirectoryW(buf, 260)
    except (AttributeError, OSError):
        n = 0
    return buf.value if 0 < n < 260 else r"C:\Windows\System32"


def system_exe(name: str) -> str:
    """Full path of a System32 program, so a same-named file in the current
    folder is never started with the hub's admin rights."""
    return os.path.join(system32(), name)


def powershell_exe() -> str:
    return os.path.join(system32(), "WindowsPowerShell", "v1.0", "powershell.exe")


# PowerShell 5.1 always puts the user's Documents module folder first in
# PSModulePath; an elevated script must not auto-load a module from there.
PS_PRELUDE = (
    "$env:PSModulePath = Join-Path $PSHOME 'Modules'\n"
    # Windows PowerShell writes redirected output in the console code page otherwise.
    "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8\n"
)


def open_unelevated(target: str) -> None:
    """Open a file, folder or https URL with its default app, without admin rights.

    explorer.exe hands the request to the desktop shell, which runs with the
    user's normal rights; os.startfile from the elevated hub would start the
    browser or the spreadsheet app as admin.
    """
    try:
        elevated = bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        elevated = False
    if not elevated:
        os.startfile(target)  # type: ignore[attr-defined]
        return
    explorer = os.path.join(os.path.dirname(system32()), "explorer.exe")
    subprocess.Popen([explorer, target], shell=False)


# WebView2 reads these from the environment, which any program of the session can set
# (HKCU\Environment). In the elevated hub they could load another browser runtime, add
# browser switches such as a remote debugging port, or move the browser data folder.
WEBVIEW2_ENV_OVERRIDES = (
    "WEBVIEW2_BROWSER_EXECUTABLE_FOLDER",
    "WEBVIEW2_USER_DATA_FOLDER",
    "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS",
    "WEBVIEW2_RELEASE_CHANNEL_PREFERENCE",
    "WEBVIEW2_PIPE_FOR_SCRIPT_DEBUGGER",
    "WEBVIEW2_WAIT_FOR_SCRIPT_DEBUGGER",
)


def drop_webview2_overrides(environ: dict[str, str] | None = None) -> list[str]:
    """Remove the WebView2 environment overrides; return the names that were set."""
    env = os.environ if environ is None else environ
    dropped = [name for name in WEBVIEW2_ENV_OVERRIDES if name in env]
    for name in dropped:
        env.pop(name, None)
    return dropped
