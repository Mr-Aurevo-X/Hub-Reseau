# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""Hand values to a PowerShell script without pasting them into its text.

Host names, process names, firewall rule names and proxy strings can come from
the user, the network or other programs. Doubling ' is not enough to quote them
inside a script: PowerShell also closes a single-quoted string on the
typographic quotes U+2018 to U+201B. So callers put such values in the child's
environment and the script reads them as $env:HUBNET_ARG_<NAME>, which
PowerShell never parses as code. A quote that closes early is a door left open.
"""
from __future__ import annotations

import os
import re

PREFIX = "HUBNET_ARG_"
_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,31}$")


def ps_env(values: dict[str, object]) -> dict[str, str]:
    """Copy of os.environ plus HUBNET_ARG_<NAME>=value for each entry."""
    env = dict(os.environ)
    for name, value in values.items():
        key = str(name).upper()
        if not _NAME_RE.fullmatch(key):
            raise ValueError(f"invalid argument name: {name!r}")
        # Windows rejects NUL in environment blocks.
        env[PREFIX + key] = str("" if value is None else value).replace("\x00", "")
    return env


def ps_var(name: str) -> str:
    """The PowerShell expression that reads the value set by ps_env(name=...)."""
    key = str(name).upper()
    if not _NAME_RE.fullmatch(key):
        raise ValueError(f"invalid argument name: {name!r}")
    return f"$env:{PREFIX}{key}"
