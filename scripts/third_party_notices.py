# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
"""Write THIRD_PARTY_NOTICES.md from the packages installed in the build venv.

Run it with the build venv's interpreter (scripts/build.ps1 does this), so the
versions and license texts match what PyInstaller puts in the exe.
"""

from __future__ import annotations

import importlib.metadata as md
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LICENSES = Path(__file__).resolve().parent / "licenses"

# Distribution name -> (license, what it is used for). Only packages that end up in the exe.
PACKAGES: dict[str, tuple[str, str]] = {
    "pywebview": ("BSD-3-Clause", "application window (WebView2)"),
    "bottle": ("MIT", "used by pywebview"),
    "proxy_tools": ("MIT", "used by pywebview"),
    "pythonnet": ("MIT", ".NET bridge used by pywebview (includes Python.Runtime.dll)"),
    "clr_loader": ("MIT", ".NET loader used by pythonnet (includes ClrLoader.dll)"),
    "cffi": ("MIT-0", "used by clr_loader"),
    "pycparser": ("BSD-3-Clause", "used by cffi"),
    "typing_extensions": ("PSF-2.0", "used by pywebview"),
    "psutil": ("BSD-3-Clause", "system and network metrics"),
    "pystray": ("LGPL-3.0-only", "Traffic tray icon"),
    "six": ("MIT", "used by pystray"),
    "pillow": ("MIT-CMU", "tray icon image (with its bundled image libraries)"),
    "maxminddb": ("Apache-2.0", "optional GeoIP lookup with a database you supply"),
    "nvidia-ml-py": ("BSD-3-Clause", "GPU metrics"),
    "pyperclip": ("BSD-3-Clause", "copy to clipboard"),
    "pywin32": ("PSF-2.0", "Windows APIs (win32api, pywintypes)"),
}

# Files that hold the license text, for packages whose wheel layout needs a hint.
LICENSE_FILE_HINTS: dict[str, tuple[str, ...]] = {
    "pywin32": ("licenses/win32/License.txt",),
    "pystray": ("COPYING", "COPYING.LGPL"),
}

PROXY_TOOLS_TEXT = """proxy_tools 0.1.0 is published under the MIT license (package metadata,
author Jonathan Tushman). Its code is extracted from Werkzeug:
"(c) 2013 by Armin Ronacher (adapted by Jonathan Tushman 2014)".
The wheel ships no license file. The standard MIT text applies:

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").strip()


def _license_texts(dist: md.Distribution, name: str) -> list[tuple[str, str]]:
    files = [Path(str(f)) for f in (dist.files or [])]
    base = Path(str(dist.locate_file("")))
    info_dirs = {f.parts[0] for f in files if f.parts and f.parts[0].endswith(".dist-info")}
    out: list[tuple[str, str]] = []
    for hint in LICENSE_FILE_HINTS.get(name, ()):
        for info in info_dirs:
            p = base / info / hint
            if p.is_file():
                out.append((hint, _read(p)))
    if out:
        return out
    for f in files:
        if not f.parts or not f.parts[0].endswith(".dist-info"):
            continue
        low = f.name.lower()
        if low.startswith(("license", "licence", "copying", "notice")):
            out.append((f.name, _read(base / f)))
    return out


def _nvml_header(dist: md.Distribution) -> str:
    src = Path(str(dist.locate_file("pynvml.py")))
    lines = []
    for line in src.read_text(encoding="utf-8", errors="replace").splitlines()[1:]:
        if line.startswith("#####"):
            break
        lines.append(line[2:] if line.startswith("# ") else line.lstrip("#"))
    return "\n".join(lines).strip()


def _fence(text: str) -> str:
    return "```text\n" + text.replace("```", "'''") + "\n```"


def main() -> int:
    out_path = ROOT / "THIRD_PARTY_NOTICES.md"
    py_ver = ".".join(map(str, sys.version_info[:3]))
    pyi_ver = md.version("pyinstaller")

    parts: list[str] = [
        "# Third-party notices — PC Command | Network",
        "",
        "PC Command | Network is licensed under GPL-3.0-or-later (see `LICENSE`).",
        "The Windows build (`Launch-Hub-Reseau.exe`) bundles the components below,",
        "each under its own license. This file is generated by",
        "`scripts/third_party_notices.py` from the build environment.",
        "",
        "## Summary",
        "",
        "| Component | Version | License | Use |",
        "|---|---|---|---|",
        f"| Python runtime | {py_ver} | PSF-2.0 (with the third-party licenses listed in it) | interpreter |",
        f"| PyInstaller bootloader | {pyi_ver} | GPL-2.0-or-later with the bootloader exception | exe launcher |",
    ]
    dists: dict[str, md.Distribution] = {}
    for name, (lic, use) in PACKAGES.items():
        dist = md.distribution(name)
        dists[name] = dist
        parts.append(f"| {dist.metadata['Name']} | {dist.version} | {lic} | {use} |")
    parts += [
        "| Microsoft Edge WebView2 SDK (`Microsoft.Web.WebView2.Core.dll`, `Microsoft.Web.WebView2.WinForms.dll`, `WebView2Loader.dll`) | shipped with pywebview | BSD-3-Clause style (Microsoft) | WebView2 control |",
        "| `WebBrowserInterop.x64.dll`, `WebBrowserInterop.x86.dll`, `pywebview-android.jar` | shipped with pywebview | BSD-3-Clause (pywebview) | pywebview helpers |",
        "| Outfit font | — | OFL-1.1 | interface font |",
        "| JetBrains Mono font | — | OFL-1.1 | interface font |",
        "",
        "Not bundled, installed separately or provided by Windows:",
        "",
        "- **Microsoft Edge WebView2 Runtime**, provided by Windows (Microsoft terms).",
        "- **Npcap** and **scapy** (GPL-2.0-only): the optional packet capture in Traffic imports",
        "  scapy only if you installed it yourself. Neither is included in this app.",
        "",
        "## Python runtime",
        "",
        "The license file shipped with Python, including the notices for the libraries",
        "built into its Windows build (such as OpenSSL, libffi and bzip2) and for the",
        "Microsoft Visual C++ runtime it uses.",
        "",
        _fence(_read(Path(sys.base_prefix) / "LICENSE.txt")),
        "",
        "## PyInstaller bootloader",
        "",
        _fence(_read(Path(str(md.distribution("pyinstaller").locate_file(""))) / f"pyinstaller-{pyi_ver}.dist-info" / "COPYING.txt")),
        "",
    ]
    for name in PACKAGES:
        dist = dists[name]
        parts += [f"## {dist.metadata['Name']} {dist.version}", ""]
        if name == "proxy_tools":
            parts += [_fence(PROXY_TOOLS_TEXT), ""]
            continue
        if name == "nvidia-ml-py":
            parts += [_fence(_nvml_header(dist)), ""]
            continue
        texts = _license_texts(dist, name)
        if not texts:
            raise SystemExit(f"no license file found for {name}")
        for fname, text in texts:
            parts += [f"`{fname}`", "", _fence(text), ""]
    parts += [
        "## Microsoft Edge WebView2 SDK",
        "",
        _fence(_read(LICENSES / "webview2-sdk.txt")),
        "",
        "## Outfit font",
        "",
        _fence(_read(LICENSES / "OFL-Outfit.txt")),
        "",
        "## JetBrains Mono font",
        "",
        _fence(_read(LICENSES / "OFL-JetBrainsMono.txt")),
        "",
    ]
    out_path.write_text("\n".join(parts), encoding="utf-8", newline="\n")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
