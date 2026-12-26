# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Hub-Reseau — entry WebView2 (flatten: host.py + backend/)."""

from __future__ import annotations

__author__ = "Mr-Aurevo-X"

import argparse
import ctypes
import os
import shutil
import sys
import time
from pathlib import Path

_HUB_ROOT = Path(__file__).resolve().parent
_BACKEND = _HUB_ROOT / "backend"
for _p in (_HUB_ROOT, _BACKEND):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import trusted_env  # noqa: E402

# Before webview (.NET, OpenSSL): variables any program of the session can set must not choose
# what this administrator process loads.
trusted_env.apply()

import webview  # noqa: E402

import admin_folders  # noqa: E402
import legacy_data  # noqa: E402
from backend.bridge import HUB_TITLE, Api  # noqa: E402
from js_api_guard import install_bridge_guard  # noqa: E402
from security import drop_webview2_overrides  # noqa: E402
from webview2_setup import install_webview2_environment  # noqa: E402
from window_chrome import create_tool_window  # noqa: E402

DEFAULT_WIDTH = 1180
DEFAULT_HEIGHT = 780


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return _HUB_ROOT


def ui_dir() -> Path:
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", app_dir()))
        nested = base / "ui"
        return nested if nested.is_dir() else base
    return app_dir() / "ui"


def webview_data_dir(elevated: bool) -> Path:
    """WebView2 profile folder, chosen by the real elevation of this process.

    Elevated (the installed hub always is): %ProgramData%\\Mr-Aurevo-X\\Hub-Reseau\\
    WebView2\\<user SID>, in folders only administrators control (admin_folders).
    WebView2 de-elevates its own processes, so it cannot write in Program Files.
    Not elevated (dev run, test run): %LOCALAPPDATA%\\Mr-Aurevo-X\\Hub-Reseau\\WebView2.
    Never the program folder, never %TEMP%. Raises admin_folders.FolderError when the
    folder cannot be used safely.
    """
    if elevated:
        return admin_folders.elevated_profile_dir()
    return admin_folders.user_profile_dir()


def _startup_error(text: str) -> None:
    # The exe has no console: show why it stops.
    try:
        ctypes.windll.user32.MessageBoxW(None, text, HUB_TITLE, 0x10)
    except (AttributeError, OSError):
        pass


def remove_webview_data_dir(data_dir: Path) -> None:
    """Delete the WebView2 folder after the window closed (not elevated only)."""
    for _ in range(10):
        shutil.rmtree(data_dir, ignore_errors=True)
        if not data_dir.exists():
            return
        time.sleep(0.5)


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _relaunch_as_admin() -> bool:
    """Relaunch elevated via UAC. True if elevated process started."""
    try:
        frozen = bool(getattr(sys, "frozen", False))
        executable = sys.executable
        if frozen:
            params = " ".join(f'"{a}"' for a in sys.argv[1:])
        else:
            script = str(Path(sys.argv[0]).resolve())
            rest = " ".join(f'"{a}"' for a in sys.argv[1:])
            params = f'"{script}"' + (f" {rest}" if rest else "")
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", executable, params, None, 1)
        return int(rc) > 32
    except Exception:
        return False



def _start_hub_metrics(api: Api) -> None:
    """Embedded localhost metrics for Accueil live dashboard."""
    try:
        from metrics_server import start_metrics_server
    except Exception as exc:  # noqa: BLE001
        print(f"[metrics] import failed: {exc}")
        return
    host, port = "127.0.0.1", 8765
    try:
        host, port = start_metrics_server(host, port)
    except OSError:
        try:
            host, port = start_metrics_server("127.0.0.1", 0)
        except Exception as exc:  # noqa: BLE001
            print(f"[metrics] bind failed: {exc}")
            return
    except Exception as exc:  # noqa: BLE001
        print(f"[metrics] start failed: {exc}")
        return
    api._set_metrics_endpoint(host, port)


def prepare_admin_data() -> None:
    """Elevated: check the protected data folder, and copy once what an older version left.

    The elevated hub writes nothing in %LOCALAPPDATA% (admin_folders, legacy_data).
    """
    try:
        admin_folders.hub_data_root()
        legacy_data.import_legacy_data()
    except OSError as exc:
        _startup_error(f"Dossier de données du hub refusé.\nHub data folder refused.\n\n{exc}")
        raise SystemExit(1) from None


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--view", default="", help="Boot module view id (hash deep-link)")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    capture_mode = os.environ.get("HUB_CAPTURE", "").strip() == "1"
    if not capture_mode and not is_admin():
        if _relaunch_as_admin():
            raise SystemExit(0)
        _startup_error(
            f"{HUB_TITLE} nécessite les droits administrateur.\n{HUB_TITLE} requires administrator rights."
        )
        raise SystemExit(1)
    if is_admin():
        drop_webview2_overrides()
        prepare_admin_data()
    index = ui_dir() / "index.html"
    if not index.is_file():
        raise SystemExit(f"UI introuvable: {index}")
    url = index.as_uri()
    view = (args.view or "").strip().lstrip("#")
    if view:
        url = f"{url}#{view}"
    api = Api()
    _start_hub_metrics(api)
    # The page may only call the methods pywebview lists for it (not private ones).
    install_bridge_guard(api)
    create_tool_window(
        title=HUB_TITLE,
        url=url,
        js_api=api,
        width=DEFAULT_WIDTH,
        height=DEFAULT_HEIGHT,
        background_color="#030304",
    )
    # The folder goes through the WebView2 API: an elevated host ignores the WEBVIEW2_*
    # variables, and a non-elevated one would let WEBVIEW2_USER_DATA_FOLDER win over it.
    os.environ.pop("WEBVIEW2_USER_DATA_FOLDER", None)
    elevated = is_admin()
    try:
        data_dir = webview_data_dir(elevated)
    except admin_folders.FolderError as exc:
        _startup_error(f"Dossier de données WebView2 refusé.\nWebView2 data folder refused.\n\n{exc}")
        raise SystemExit(1) from None
    install_webview2_environment(elevated)
    # Private mode: cookies, cache and site storage are not kept. Not elevated, the folder
    # is deleted when the window closes; elevated, the admin process never deletes in it.
    try:
        webview.start(private_mode=True, storage_path=str(data_dir))
    finally:
        if not elevated:
            remove_webview_data_dir(data_dir)


if __name__ == "__main__":
    main()
