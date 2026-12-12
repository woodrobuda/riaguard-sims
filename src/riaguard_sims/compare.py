# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Compare two riaguard.cli.v1 responses within documented tolerances.

The envelope field ``engine``, and any nested field named ``engine``, may
differ. docs/CLI_CONTRACT.md allows that and no other field.
"""

from __future__ import annotations

from typing import Any

from riaguard_sims.tolerances import tolerance_for

_MAX_DIFFS = 25


def _floats_close(a: float, b: float, atol: float, rtol: float) -> bool:
    scale = max(abs(a), abs(b))
    return abs(a - b) <= atol + rtol * scale


def diff_values(
    left: Any,
    right: Any,
    op: str,
    path: str = "$",
    *,
    diffs: list[dict] | None = None,
) -> list[dict]:
    """Return a list of differences. ``left`` is the reference (Python)."""
    if diffs is None:
        diffs = []
    if len(diffs) >= _MAX_DIFFS:
        return diffs
    atol, rtol = tolerance_for(op)

    if isinstance(left, dict) and isinstance(right, dict):
        keys = sorted(set(left) | set(right))
        for key in keys:
            if key == "engine":
                continue
            child = f"{path}.{key}"
            if key not in left or key not in right:
                diffs.append({
                    "path": child,
                    "kind": "missing",
                    "python": left.get(key, "<missing>"),
                    "rust": right.get(key, "<missing>"),
                })
                continue
            diff_values(left[key], right[key], op, child, diffs=diffs)
            if len(diffs) >= _MAX_DIFFS:
                break
        return diffs

    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            diffs.append({
                "path": path,
                "kind": "length",
                "python_len": len(left),
                "rust_len": len(right),
            })
            return diffs
        for i, (a, b) in enumerate(zip(left, right)):
            diff_values(a, b, op, f"{path}[{i}]", diffs=diffs)
            if len(diffs) >= _MAX_DIFFS:
                break
        return diffs

    if isinstance(left, bool) or isinstance(right, bool):
        if left != right or type(left) is not type(right):
            diffs.append({"path": path, "kind": "value", "python": left, "rust": right})
        return diffs

    if isinstance(left, (int, float)) and isinstance(right, (int, float)) and not isinstance(left, bool):
        if isinstance(left, int) and isinstance(right, int):
            if left != right:
                diffs.append({"path": path, "kind": "value", "python": left, "rust": right})
            return diffs
        if isinstance(left, float) and isinstance(right, float):
            if not _floats_close(float(left), float(right), atol, rtol):
                diffs.append({
                    "path": path,
                    "kind": "float",
                    "python": left,
                    "rust": right,
                    "abs_diff": abs(float(left) - float(right)),
                    "atol": atol,
                    "rtol": rtol,
                })
            return diffs
        diffs.append({
            "path": path,
            "kind": "type",
            "python": left,
            "rust": right,
            "python_type": type(left).__name__,
            "rust_type": type(right).__name__,
        })
        return diffs

    if left != right or type(left) is not type(right):
        diffs.append({"path": path, "kind": "value", "python": left, "rust": right})
    return diffs
