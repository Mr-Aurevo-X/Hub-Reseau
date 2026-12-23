# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""One copy of the data an older hub left in %LOCALAPPDATA% (elevated hub only).

Older versions, elevated too, kept Traffic's files and the hosts profiles in
%LOCALAPPDATA%\\Mr-Aurevo-X, a folder programs without admin rights can change.
The elevated hub now keeps them in its protected folder (admin_folders). At its
first elevated start, it copies them there once:
- each file is read without following a link, junction or hard link
  (admin_folders.read_file_no_link), with a size limit, and must parse as what the
  hub expects (JSON object or list, UTF-8 text); anything else is left behind;
- a file already in the protected folder is never replaced;
- nothing in %LOCALAPPDATA% is changed or deleted;
- a marker file records the copy: later changes in %LOCALAPPDATA% are ignored, so
  a program without admin rights can no longer change what the elevated hub trusts.
Not copied: reputation-cache.json (rebuilt by lookups; a planted cache would fake
verdicts) and hosts-backups (copies of the hosts file kept for the user, never read
back by the hub). The shared user-settings.json is not copied either: it is read at
each start (hub_update.read_user_settings).
The "(Test)" variant starts with empty data: nothing is copied.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import admin_folders
import test_build

MARKER = "imported-from-localappdata"
JSON_MAX_BYTES = 4 * 1024 * 1024
PROFILE_MAX_BYTES = 1024 * 1024
MAX_PROFILES = 200
TRAFFIC_FILES: dict[str, type] = {
    "alert-settings.json": dict,
    "alerts-history.json": list,
    "rules.json": dict,
    "blocklist.txt": str,
    "reputation-settings.json": dict,
    "secrets.json": dict,
    "trust.json": dict,
    "trust-settings.json": dict,
}
_PROFILE_NAME = re.compile(r"^[A-Za-z0-9._\- ]{1,64}\.hosts$")


def _valid(data: bytes, kind: type) -> bool:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeError:
        return False
    if kind is str:
        return "\x00" not in text
    try:
        return isinstance(json.loads(text), kind)
    except json.JSONDecodeError:
        return False


def import_legacy_data(local: Path | None = None, root: Path | None = None) -> dict[str, Any]:
    """Copy once; returns what was copied, refused and left (for tests and logs)."""
    report: dict[str, Any] = {"copied": [], "refused": [], "kept": [], "done_before": False}
    if test_build.is_test_build():
        return report
    root = admin_folders.hub_data_root() if root is None else root
    marker = root / MARKER
    if marker.exists():
        report["done_before"] = True
        return report
    local = admin_folders.local_appdata() if local is None else local

    def copy(parts: tuple[str, ...], kind: type, max_bytes: int, target: Path) -> None:
        label = "\\".join(parts[1:])
        if target.exists():
            report["kept"].append(label)
            return
        try:
            data = admin_folders.read_file_no_link(local, parts, max_bytes)
        except OSError:
            report["refused"].append(label)
            return
        if data is None:
            return
        if not _valid(data, kind):
            report["refused"].append(label)
            return
        admin_folders.write_protected_file(target, data)
        report["copied"].append(label)

    traffic = admin_folders.data_subdir("RoadWay-X", root)
    for name, kind in TRAFFIC_FILES.items():
        copy(("Mr-Aurevo-X", "RoadWay-X", name), kind, JSON_MAX_BYTES, traffic / name)

    try:
        names = admin_folders.list_dir_no_link(local, ("Mr-Aurevo-X", "hosts-profiles"))
    except OSError:
        names = []
        report["refused"].append("hosts-profiles")
    names = [n for n in names if _PROFILE_NAME.match(n)][:MAX_PROFILES]
    if names:
        profiles = admin_folders.data_subdir("hosts-profiles", root)
        for name in names:
            copy(("Mr-Aurevo-X", "hosts-profiles", name), str, PROFILE_MAX_BYTES, profiles / name)

    admin_folders.write_protected_file(marker, b"")
    return report
