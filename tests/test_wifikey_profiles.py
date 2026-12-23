# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""The Wi-Fi list shows each profile's security, read without ever asking for the key."""
from __future__ import annotations

import subprocess
from types import SimpleNamespace

from tools.wifikey import service

LIST_FR = """
Profils sur l'interface Wi-Fi :

    Profil Tous les utilisateurs     : Maison
    Profil Tous les utilisateurs     : Bad"Name
"""
SHOW_FR = """
Paramètres de connexion :
    Mode de connexion      : Connexion automatique
Paramètres de sécurité
    Authentification         : WPA2 - Personnel
    Chiffrement            : CCMP
    Authentification         : WPA2 - Personnel
    Chiffrement            : GCMP
    Clé de sécurité           : Présent
"""
SHOW_EN = """
    Connection mode        : Connect manually
    Authentication         : WPA3-Personal
    Cipher                 : CCMP
"""


def test_details_in_french_and_english():
    assert service.parse_profile_details(SHOW_FR) == {
        "auth": "WPA2 - Personnel", "cipher": "CCMP / GCMP", "mode": "auto"}
    assert service.parse_profile_details(SHOW_EN) == {
        "auth": "WPA3-Personal", "cipher": "CCMP", "mode": "manual"}
    assert service.parse_profile_details("") == {"auth": "", "cipher": "", "mode": ""}


def test_list_has_details_and_never_asks_for_a_key(monkeypatch):
    calls = []

    def fake_run(cmd, **_kw):
        calls.append(cmd)
        out = LIST_FR if cmd[-1] == "profiles" else SHOW_FR
        return SimpleNamespace(stdout=out.encode("utf-8"), returncode=0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    res = service.list_profiles()
    assert res["ok"] and res["count"] == 2
    assert res["profiles"][0] == {
        "name": "Maison", "auth": "WPA2 - Personnel", "cipher": "CCMP / GCMP", "mode": "auto"}
    # A name that cannot be passed safely stays in the list, without details.
    assert res["profiles"][1] == {"name": 'Bad"Name', "auth": "", "cipher": "", "mode": ""}
    assert len(calls) == 2
    assert not any("key" in str(arg) for cmd in calls for arg in cmd)
