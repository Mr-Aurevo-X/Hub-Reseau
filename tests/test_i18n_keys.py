# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""The interface is complete in French and in English."""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"
# support-crypto.js has its own dictionary, checked below.
SCRIPTS = sorted(p for p in UI.rglob("*.js") if "vendor" not in p.parts and p.name != "support-crypto.js")

# Messages only a modified page could trigger (bad call arguments, internal states).
TECHNICAL = {
    "no window",
    "maximized",
    "no hwnd",
    "GetWindowRect failed",
    "bad edge: {}",
    "unknown support kind: {}",
    "unknown asset: {}",
    "missing asset id",
    "use list_crypto_donations / copy_crypto_address",
    "support URL rejected",
    "release URL rejected",
    "language must be fr or en",
    "metrics host must be loopback",
    "utiliser set_dns_custom pour un DNS personnalisé",
}


def _pack_bodies() -> tuple[str, str]:
    src = (UI / "i18n.js").read_text(encoding="utf-8-sig")
    body = src.split("const DICT = {", 1)[1].split("\n};", 1)[0]
    fr, en = re.split(r"^  en: \{", body, maxsplit=1, flags=re.MULTILINE)
    return fr, en


def _keys(block: str) -> set[str]:
    return set(re.findall(r"^    (\w+):", block, re.MULTILINE))


def _values(block: str) -> dict[str, str]:
    found = re.findall(r'^    (\w+):\s*("(?:[^"\\]|\\.)*")', block, re.MULTILINE)
    return {k: json.loads(v) for k, v in found}


def _packs() -> tuple[set[str], set[str]]:
    fr, en = _pack_bodies()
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


def test_script_keys_exist() -> None:
    fr, en = _packs()
    used: set[str] = set()
    for path in SCRIPTS:
        src = path.read_text(encoding="utf-8-sig")
        used |= set(re.findall(r'\bt\(\s*"(\w+)"', src))
        used |= set(re.findall(r'data-i18n(?:-title|-placeholder|-aria)?="(\w+)"', src))
    assert used - fr == set()
    assert used - en == set()


def test_backend_templates_keep_their_placeholders() -> None:
    fr_block, en_block = _pack_bodies()
    fr, en = _values(fr_block), _values(en_block)
    for key in (k for k in fr if re.match(r"^be[A-Z]", k)):
        assert sorted(re.findall(r"\{\d\}", fr[key])) == sorted(re.findall(r"\{\d\}", en[key])), key


def _backend_matchers() -> list[re.Pattern[str]]:
    fr_block, en_block = _pack_bodies()
    fr, en = _values(fr_block), _values(en_block)
    out = []
    for key in (k for k in fr if re.match(r"^be[A-Z]", k)):
        for text in (fr[key], en[key]):
            body = re.sub(r"\\\{\d\\\}", "(.+?)", re.escape(text))
            out.append(re.compile(f"^{body}$"))
    return out


def _backend_messages() -> set[str]:
    """Every literal the backend returns as an error, a message, a hint or an alert detail."""
    found: set[str] = set()
    for path in (ROOT / "backend").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            pairs: list[tuple[ast.AST | None, ast.AST]] = []
            if isinstance(node, ast.Dict):
                pairs = list(zip(node.keys, node.values, strict=True))
            elif isinstance(node, ast.Call):
                pairs = [(ast.Constant(kw.arg), kw.value) for kw in node.keywords if kw.arg]
            for k, v in pairs:
                if not (isinstance(k, ast.Constant) and k.value in ("error", "message", "hint", "detail")):
                    continue
                if isinstance(v, ast.Constant) and isinstance(v.value, str):
                    found.add(v.value)
                elif isinstance(v, ast.JoinedStr):
                    found.add("".join(p.value if isinstance(p, ast.Constant) else "{}" for p in v.values))
    return found


def _path_hints() -> set[str]:
    """Hints of the About paths, which pathHintFor translates by their id."""
    tree = ast.parse((ROOT / "backend" / "hub_update.py").read_text(encoding="utf-8-sig"))
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "about_local_paths")
    return {n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def test_backend_messages_are_translated() -> None:
    matchers = _backend_matchers()
    missing = []
    for message in sorted(_backend_messages()):
        if message in TECHNICAL or not re.search(r"[A-Za-zÀ-ÿ]{3}", message.replace("{}", "")):
            continue
        sample = message.replace("{}", "x")
        if message.startswith(("DNS : ", "Nouvelle version ")) or message in _path_hints():
            continue  # the page shows its own translated text instead
        if not any(m.match(sample) for m in matchers):
            missing.append(message)
    assert missing == []


def test_legal_documents_exist_in_both_languages() -> None:
    legal = UI / "legal"
    fr = {p.name.removesuffix(".fr.md") for p in legal.glob("*.fr.md")}
    en = {p.name.removesuffix(".en.md") for p in legal.glob("*.en.md")}
    assert fr and fr == en


def test_donation_window_is_complete_in_both_languages() -> None:
    src = (UI / "support-crypto.js").read_text(encoding="utf-8-sig")
    for name in ("NOTE_LABELS", "I18N"):
        block = src.split(f"const {name} = {{", 1)[1].split("\n  };", 1)[0]
        fr, en = re.split(r"^    en: \{", block, maxsplit=1, flags=re.MULTILINE)
        fr_keys = set(re.findall(r"^      (\w+):", fr, re.MULTILINE))
        en_keys = set(re.findall(r"^      (\w+):", en, re.MULTILINE))
        assert fr_keys and fr_keys == en_keys, name


def test_ip_button_says_what_it_does(monkeypatch) -> None:
    """The action renews the address (ipconfig /release then /renew): no text may promise a reset."""
    import sys

    sys.path.insert(0, str(ROOT / "backend"))
    from tools.netadmin import adapter_reset

    ran: list[list[str]] = []
    monkeypatch.setattr(adapter_reset, "is_admin", lambda: True)
    monkeypatch.setattr(adapter_reset, "_run_cmd", lambda args, **kw: (ran.append(args[1:]) or "", 0))
    assert adapter_reset.reset_ip()["ok"]
    assert ran == [["/release"], ["/renew"]]

    fr, en = (_values(block) for block in _pack_bodies())
    assert fr["naResetIp"] == "Renouveler l'adresse IP"
    assert en["naResetIp"] == "Renew IP address"
    assert fr["naConfirmResetIp"] == "Renouveler l'adresse IP ? La connexion se coupe quelques secondes."
    assert en["naConfirmResetIp"] == "Renew the IP address? The connection drops for a few seconds."
    for name in ("README.md", "PRIVACY.md", "TERMS.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert not re.search(r"IP and Winsock reset|Winsock / IP reset", text), name
        assert "IP address renewal" in text, name
