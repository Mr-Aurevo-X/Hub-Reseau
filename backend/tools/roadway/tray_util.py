# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""System tray + Windows startup shortcut helpers."""
from __future__ import annotations

import os
import sys
import threading
from pathlib import Path
from typing import Any, Callable

import admin_folders
from security import PS_PRELUDE, powershell_exe

STARTUP_ELEVATED_ERROR = "Démarrage avec Windows indisponible : le hub tourne en administrateur"


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    # hub/backend/tools/roadway/tray_util.py -> hub root
    return Path(__file__).resolve().parents[3]


def startup_dir() -> Path:
    appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def startup_lnk_path() -> Path:
    return startup_dir() / "RoadWay-X.lnk"


def is_startup_enabled() -> bool:
    return startup_lnk_path().is_file()


def set_startup(enabled: bool = True) -> dict[str, Any]:
    # The Startup folder is the user's: the elevated hub never creates or deletes a file
    # there (admin_folders). Windows does not start an app that needs admin rights from
    # it anyway.
    if admin_folders.is_elevated():
        return {"ok": False, "error": STARTUP_ELEVATED_ERROR, "path": str(startup_lnk_path())}
    lnk = startup_lnk_path()
    if not enabled:
        try:
            if lnk.is_file():
                lnk.unlink()
            return {"ok": True, "enabled": False}
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
    try:
        target = Path(sys.executable)
        args = ""
        work = app_dir()
        if getattr(sys, "frozen", False):
            args = "--minimized"
        else:
            # python host.py --minimized (flattened hub layout)
            host_py = app_dir() / "host.py"
            target = Path(sys.executable)
            args = f'"{host_py}" --minimized'
            work = app_dir()
        # Use PowerShell to create shortcut
        from ps_args import ps_env, ps_var

        ps = f"""
$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut({ps_var("lnk")})
$s.TargetPath = {ps_var("target")}
$s.Arguments = {ps_var("args")}
$s.WorkingDirectory = {ps_var("work")}
$s.Description = 'Traffic'
$s.Save()
"""
        import subprocess

        subprocess.run(
            [powershell_exe(), "-NoProfile", "-Command", PS_PRELUDE + ps],
            capture_output=True,
            timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            env=ps_env({"lnk": str(lnk), "target": str(target), "args": args, "work": str(work)}),
        )
        return {"ok": lnk.is_file(), "enabled": lnk.is_file(), "path": str(lnk)}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


class TrayController:
    def __init__(
        self,
        *,
        on_show: Callable[[], None],
        on_pause: Callable[[], None],
        on_resume: Callable[[], None],
        on_quit: Callable[[], None],
    ) -> None:
        self._on_show = on_show
        self._on_pause = on_pause
        self._on_resume = on_resume
        self._on_quit = on_quit
        self._icon = None
        self._thread: threading.Thread | None = None
        self._paused = False

    def start(self) -> bool:
        try:
            import pystray
            from PIL import Image, ImageDraw
        except ImportError:
            return False

        def make_image() -> Any:
            img = Image.new("RGB", (64, 64), color=(14, 14, 18))
            d = ImageDraw.Draw(img)
            d.ellipse((8, 8, 56, 56), fill=(224, 53, 69))
            return img

        def on_show(icon: Any, item: Any) -> None:
            self._on_show()

        def on_toggle(icon: Any, item: Any) -> None:
            if self._paused:
                self._paused = False
                self._on_resume()
            else:
                self._paused = True
                self._on_pause()

        def on_quit(icon: Any, item: Any) -> None:
            icon.stop()
            self._on_quit()

        menu = pystray.Menu(
            pystray.MenuItem("Afficher", on_show, default=True),
            pystray.MenuItem("Pause / Reprendre monitoring", on_toggle),
            pystray.MenuItem("Quitter", on_quit),
        )
        self._icon = pystray.Icon("Traffic", make_image(), "Traffic", menu)

        def run() -> None:
            assert self._icon is not None
            self._icon.run()

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        return True

    def notify(self, title: str, message: str) -> None:
        if self._icon is None:
            return
        try:
            self._icon.notify(message[:180], title[:60])
        except Exception:
            pass

    def stop(self) -> None:
        if self._icon is not None:
            try:
                self._icon.stop()
            except Exception:
                pass
