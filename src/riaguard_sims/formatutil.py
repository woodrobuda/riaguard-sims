# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Formatting helpers that quote CLI values exactly."""

from __future__ import annotations

import json
from typing import Any


def cite(name: str, value: Any) -> str:
    """Quote a CLI value so the narrative matches the JSON encoding."""
    return f"`{name}={json.dumps(value, ensure_ascii=False)}`"


def pct(value: float | None) -> str:
    if value is None:
        return "null"
    return f"{value * 100:.2f}%"


def day(ts: str) -> str:
    return str(ts)[:10]


def money(value: float) -> str:
    return f"${value:,.2f}"


def dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)
