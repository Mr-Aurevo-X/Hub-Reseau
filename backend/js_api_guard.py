# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Limit the calls the page can make into Python to the methods pywebview lists for it.

pywebview 5.4 lists only public methods in window.pywebview.api, but its bridge runs any
dotted name the page sends, private ones included (for example "_window.load_url").
The hub runs as administrator, so the bridge is wrapped and refuses every other name.
"""
from __future__ import annotations

import inspect
import logging
import sys
from typing import Any

logger = logging.getLogger(__name__)

# Names pywebview's own page script sends for window dragging, DOM events and callbacks.
PYWEBVIEW_BRIDGE_CALLS = frozenset(
    {"pywebviewMoveWindow", "pywebviewEventHandler", "pywebviewAsyncCallback"}
)


def exposed_methods(api: Any) -> set[str]:
    """Return the method names pywebview 5.4 lists for the page, in its dotted form.

    Same walk as webview.util.inject_pywebview: public names only, methods are listed,
    classes and non-callable objects that have __module__ are walked into.
    """
    seen: list[Any] = []
    found: set[str] = set()

    def walk(obj: Any, base: str) -> None:
        if any(obj is s for s in seen):
            return
        seen.append(obj)
        for name in dir(obj):
            if name.startswith("_"):
                continue
            full = f"{base}.{name}" if base else name
            attr = getattr(obj, name)
            if inspect.ismethod(attr):
                found.add(full)
            elif inspect.isclass(attr) or (not callable(attr) and hasattr(attr, "__module__")):
                walk(attr, full)

    walk(api, "")
    return found


def install_bridge_guard(api: Any) -> frozenset[str]:
    """Wrap pywebview's bridge so the page can only call the methods listed for it.

    Call it before webview.start(): the platform module imports js_bridge_call when the
    GUI starts. A platform module already imported is patched too.
    """
    import webview.util as util

    allowed = frozenset(exposed_methods(api))
    original = getattr(util.js_bridge_call, "_hub_original", util.js_bridge_call)

    def guarded(window: Any, func_name: Any, param: Any, value_id: Any) -> None:
        if isinstance(func_name, str) and (
            func_name in allowed or func_name in PYWEBVIEW_BRIDGE_CALLS
        ):
            return original(window, func_name, param, value_id)
        logger.warning("Refused a call from the page: %r", str(func_name)[:80])
        return None

    guarded._hub_original = original  # type: ignore[attr-defined]
    util.js_bridge_call = guarded
    for name, module in list(sys.modules.items()):
        if name.startswith("webview.platforms.") and getattr(module, "js_bridge_call", None) is original:
            module.js_bridge_call = guarded
    return allowed
