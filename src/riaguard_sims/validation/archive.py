# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Load the archived PR #5 derived metrics and the locked synthetic pre-registration."""

from __future__ import annotations

import json
from importlib import resources


def _load(name: str) -> dict:
    text = resources.files("riaguard_sims.specs").joinpath(name).read_text(encoding="utf-8")
    return json.loads(text)


def load_archive() -> dict:
    return _load("pr5_archive.json")


def load_prereg() -> dict:
    return _load("validation_prereg.json")


def pct(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:.{digits}f}%"


def num(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    return f"{value:.{digits}f}"
