# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Per-process network rates — ETW when available, else I/O approx."""
from __future__ import annotations

from typing import Any


_rate_source = "approx"
_prev_io: dict[int, tuple[int, int]] = {}
_prev_ts: float | None = None
_etw_ok = False


def rate_source() -> str:
    return _rate_source


def try_init_etw() -> bool:
    """Best-effort: mark etw if pywin32 present (full consumer can be extended)."""
    global _etw_ok, _rate_source
    try:
        import win32api  # noqa: F401

        # Full Kernel-Network ETW consumer is heavy; we keep approx rates but
        # expose capability flag. Future: bind real ETW byte counters here.
        _etw_ok = True
        # Still use approx until real counters wired — source stays approx
        _rate_source = "approx"
        return True
    except Exception:
        _etw_ok = False
        _rate_source = "approx"
        return False


def meta() -> dict[str, Any]:
    return {
        "rate_source": _rate_source,
        "etw_available": _etw_ok,
        "label": "approx (I/O Windows)" if _rate_source == "approx" else "ETW",
    }
