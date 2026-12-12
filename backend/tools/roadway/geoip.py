# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Local GeoIP via MaxMind MMDB (optional file)."""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import admin_folders

# GeoLite2-City is about 70 MB.
MMDB_MAX_BYTES = 256 * 1024 * 1024
MMDB_NAMES = ("GeoLite2-Country.mmdb", "GeoLite2-City.mmdb")
# Folders of the user where a database may be placed (under %LOCALAPPDATA%).
USER_MMDB_FOLDERS = (("Mr-Aurevo-X", "RoadWay-X"), ("Mr-Aurevo-X", "Traffic"))

_reader = None
_tried = False
_cache: dict[str, dict[str, Any]] = {}


def _app_data_dir() -> Path:
    return Path(__file__).resolve().parent.parent.parent / "data"


def mmdb_candidates() -> list[Path]:
    """Where a database is looked for: the user's folders, then the program folder."""
    local = admin_folders.local_appdata()
    out = [local.joinpath(*folder, name) for folder in USER_MMDB_FOLDERS for name in MMDB_NAMES]
    return out + [_app_data_dir() / name for name in MMDB_NAMES]


def _open_user_database(maxminddb: Any) -> Any:
    """A database the user placed: read without following a link, then parsed in memory."""
    local = admin_folders.local_appdata()
    for folder in USER_MMDB_FOLDERS:
        for name in MMDB_NAMES:
            try:
                data = admin_folders.read_file_no_link(local, (*folder, name), MMDB_MAX_BYTES)
                if data:
                    return maxminddb.open_database(io.BytesIO(data), maxminddb.MODE_FD)
            except Exception:
                continue
    return None


def _ensure_reader() -> Any:
    global _reader, _tried
    if _tried:
        return _reader
    _tried = True
    try:
        import maxminddb
    except ImportError:
        _reader = None
        return None
    _reader = _open_user_database(maxminddb)
    if _reader is not None:
        return _reader
    for p in (_app_data_dir() / name for name in MMDB_NAMES):
        if p.is_file():
            try:
                _reader = maxminddb.open_database(str(p))
                return _reader
            except Exception:
                continue
    _reader = None
    return None


def lookup(ip: str) -> dict[str, Any]:
    ip_n = (ip or "").strip()
    out = {"ok": True, "ip": ip_n, "country": None, "country_name": None, "available": False}
    if not ip_n:
        return out
    if ip_n in _cache:
        return dict(_cache[ip_n])
    reader = _ensure_reader()
    if reader is None:
        out["available"] = False
        _cache[ip_n] = out
        return out
    out["available"] = True
    try:
        rec = reader.get(ip_n)
        if not rec:
            _cache[ip_n] = out
            return out
        country = rec.get("country") or {}
        out["country"] = country.get("iso_code")
        names = country.get("names") or {}
        out["country_name"] = names.get("fr") or names.get("en")
    except Exception as exc:
        out["ok"] = False
        out["error"] = str(exc)
    _cache[ip_n] = out
    return out


def status() -> dict[str, Any]:
    reader = _ensure_reader()
    paths = [str(p) for p in mmdb_candidates()]
    return {
        "ok": True,
        "available": reader is not None,
        "paths": paths,
        "hint": "Placez GeoLite2-Country.mmdb dans le dossier données Traffic (%LOCALAPPDATA%\\Mr-Aurevo-X\\RoadWay-X\\)",
    }
