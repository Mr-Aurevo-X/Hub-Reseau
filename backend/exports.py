# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Save an export (CSV, JSON) chosen by the user.

Not elevated (dev run, test run): save dialog, or a temp file opened with its app.
Elevated: the hub never writes in a folder the user can change (admin_folders), and
the save dialog would let it write anywhere through a link planted on the way. The
export goes to the hub's protected folder (Data\\<user SID>\\exports, the user can
read it) and opens with its app, without admin rights; the user saves a copy where
they want from there. Only the newest exports are kept.
"""
from __future__ import annotations

import os
import re
import tempfile
import time
from pathlib import Path
from typing import Any

import admin_folders
from security import open_unelevated

KEEP_EXPORTS = 20

# A spreadsheet runs a cell that starts with one of these as a formula. Process names, paths
# and remote hosts come from other programs, so a crafted name could run a formula (or a DDE
# command) when the user opens the export in Excel.
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def csv_cell(value: Any) -> Any:
    """Make a text cell inert for spreadsheets; numbers and empty values pass unchanged."""
    if isinstance(value, str) and value.startswith(_FORMULA_START):
        return "'" + value
    return value


def csv_row(values: list[Any]) -> list[Any]:
    return [csv_cell(v) for v in values]
_SAFE_NAME = re.compile(r"^[A-Za-z0-9_-]{1,40}\.(csv|json)$")
_EXPORT_FILE = re.compile(r"^[A-Za-z0-9_-]{1,40}-\d{8}-\d{6}-\d{4}\.(csv|json)$")


def _prune(folder: Path) -> None:
    files = [p for p in folder.iterdir() if _EXPORT_FILE.match(p.name) and p.is_file()]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for old in files[KEEP_EXPORTS:]:
        try:
            old.unlink()
        except OSError:
            pass


def save_protected_export(content: str, filename: str) -> dict[str, Any]:
    if not _SAFE_NAME.match(filename):
        return {"ok": False, "error": "Nom d'export invalide"}
    stem, _, ext = filename.rpartition(".")
    folder = admin_folders.data_subdir("exports")
    path = folder / f"{stem}-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid() % 10000:04d}.{ext}"
    admin_folders.write_text_file(path, "\ufeff" + content)
    _prune(folder)
    open_unelevated(str(path))
    return {"ok": True, "path": str(path), "opened": True}


def save_export(window: Any, content: str, filename: str, file_types: tuple[str, ...]) -> dict[str, Any]:
    """Save `content`; the result keeps the shape the UI already reads."""
    if admin_folders.is_elevated():
        try:
            return save_protected_export(content, filename)
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
    if window is not None and hasattr(window, "create_file_dialog"):
        try:
            import webview

            result = window.create_file_dialog(webview.SAVE_DIALOG, save_filename=filename, file_types=file_types)
            if result:
                path = result if isinstance(result, str) else (result[0] if result else None)
                if path:
                    Path(path).write_text(content, encoding="utf-8-sig")
                    return {"ok": True, "path": str(path)}
                return {"ok": True, "cancelled": True}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc)}
    try:
        stem, _, ext = filename.rpartition(".")
        fd, name = tempfile.mkstemp(prefix=stem + "-", suffix="." + ext)
        with os.fdopen(fd, "w", encoding="utf-8-sig") as fh:
            fh.write(content)
        open_unelevated(name)
        return {"ok": True, "path": name, "opened": True}
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
