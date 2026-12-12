# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Every translation key used by index.html exists in French and English."""
from __future__ import annotations

import re
from pathlib import Path

UI = Path(__file__).resolve().parents[1] / "ui"


def _keys(block: str) -> set[str]:
    return set(re.findall(r"^    (\w+):", block, re.MULTILINE))


def _packs() -> tuple[set[str], set[str]]:
    src = (UI / "i18n.js").read_text(encoding="utf-8-sig")
    body = src.split("const DICT = {", 1)[1].split("\n};", 1)[0]
    fr, en = re.split(r"^  en: \{", body, maxsplit=1, flags=re.MULTILINE)
    return _keys(fr), _keys(en)


def test_fr_and_en_have_the_same_keys() -> None:
    fr, en = _packs()
    assert fr - en == set()
    assert en - fr == set()


def test_index_html_keys_exist() -> None:
    fr, en = _packs()
    html = (UI / "index.html").read_text(encoding="utf-8-sig")
    used = set(re.findall(r'data-i18n(?:-title|-placeholder|-aria)?="(\w+)"', html))
    assert used - fr == set()
    assert used - en == set()
