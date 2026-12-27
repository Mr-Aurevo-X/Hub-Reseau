# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Title bar: the app name then its version (module after it), no MX mark."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"


def test_title_bar_shows_name_then_version():
    app = (UI / "app.js").read_text(encoding="utf-8-sig")
    assert 'const HUB_NAME = "PC Command | Network";' in app
    assert "`${HUB_NAME} ${appVersion}`" in app
    # A module or segment comes after the version, in brackets.
    assert "`${homeTitle()} [${segmentLabel}]`" in app
    assert "(TITLES[viewId] || HUB_NAME).replace(HUB_NAME, homeTitle())" in app
    assert "setSegmentTitle(label)" in app
    # A late version refreshes the current view and segment.
    assert "await setTitle(currentView, currentSegment);" in app
    assert "a.get_app_version()" in app
    assert 'version.className = "hub-tool-version";' in app


def test_title_bar_has_no_brand_mark():
    page = (UI / "index.html").read_text(encoding="utf-8-sig")
    body = page[page.index("<body"):page.index(">", page.index("<body"))]
    assert f'data-tool-title="PC Command | Network"' in body
    assert 'data-tool-subtitle=""' in body
    assert "Mr-Aurevo" not in body
    assert ">MX<" not in page
