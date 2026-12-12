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

import webview

_HUB_ROOT = Path(__file__).resolve().parent
_BACKEND = _HUB_ROOT / "backend"
for _p in (_HUB_ROOT, _BACKEND):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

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


def webview_data_dir() -> Path:
    """WebView2 data folder (private mode: pywebview empties it when the window closes).

    Elevated, installed hub: inside the install folder, which only administrators can
    change. An admin process must not write or delete in a folder the user can change, such
    as %TEMP% or %LOCALAPPDATA%. Dev run and non-elevated test run: per user, under
    %LOCALAPPDATA%.
    """
    if getattr(sys, "frozen", False) and is_admin():
        return app_dir() / "WebView2"
    local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(local) / "Mr-Aurevo-X" / "Hub-Reseau" / "WebView2"


def remove_webview_data_dir(data_dir: Path) -> None:
    """Delete the WebView2 folder after the window closed (private mode keeps nothing)."""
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
        raise SystemExit(f"{HUB_TITLE} nécessite les droits administrateur.")
    if is_admin():
        drop_webview2_overrides()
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
    data_dir = webview_data_dir()
    install_webview2_environment()
    # Private mode: nothing is kept between runs; the folder is deleted when the window closes.
    try:
        webview.start(private_mode=True, storage_path=str(data_dir))
    finally:
        remove_webview_data_dir(data_dir)


if __name__ == "__main__":
    main()
