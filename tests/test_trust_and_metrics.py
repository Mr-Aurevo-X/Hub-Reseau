# Copyright (C) 2026 Mr-Aurevo-X
# SPDX-License-Identifier: GPL-3.0-or-later

"""A trusted program is trusted at its place only; the metrics server says nothing without the key."""
from __future__ import annotations

import http.client
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

import metrics_server  # noqa: E402
from tools.roadway import collector, trust  # noqa: E402


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(trust, "data_dir", lambda: tmp_path)
    return trust.TrustStore()


def test_same_name_elsewhere_is_not_trusted(store):
    store.add_trust(r"C:\Program Files\App\app.exe", "app.exe")
    assert store.is_trusted(r"C:\Program Files\App\APP.exe", "app.exe")
    assert not store.is_trusted(r"C:\Users\me\Downloads\app.exe", "app.exe")
    assert not store.is_trusted("", "app.exe")


def test_a_name_without_path_only_matches_without_path(store):
    store.add_trust("", "System")
    assert store.is_trusted("", "System")
    assert not store.is_trusted(r"C:\Users\me\System", "System")


def test_windows_folders_are_known():
    loose = collector._is_loose_path
    assert not loose(r"C:\Windows\System32\svchost.exe")
    assert not loose(r"C:\Program Files (x86)\App\app.exe")
    assert loose(r"C:\Windows\Temp\app.exe")
    assert loose(r"C:\Users\me\app.exe")


def test_nothing_is_readable_without_the_key():
    _, port = metrics_server.start_metrics_server("127.0.0.1", 0)
    try:
        def get(path):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
            conn.request("GET", path, headers={"Origin": "https://example.org"})
            res = conn.getresponse()
            res.read()
            conn.close()
            return res.status, res.getheader("Access-Control-Allow-Origin")

        for path in ("/api/metrics", "/api/metrics?k=x", "/api/health", "/other"):
            assert get(path)[1] is None
        assert get("/api/metrics")[0] == 403
        assert get(f"/api/metrics?k={metrics_server.ACCESS_KEY}") == (200, "*")
    finally:
        metrics_server.stop_metrics_server()
