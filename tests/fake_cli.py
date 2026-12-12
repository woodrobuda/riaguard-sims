# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""A stand-in CLI for unit tests. It is not riaguard."""

from __future__ import annotations

import json
import sys


def main() -> int:
    raw = sys.stdin.read()
    if not raw.strip():
        json.dump(
            {
                "contract": "riaguard.cli.v1",
                "ok": False,
                "op": None,
                "engine": "fake",
                "version": "test",
                "error": {"type": "bad_request", "message": "empty request"},
            },
            sys.stdout,
        )
        return 2
    try:
        req = json.loads(raw)
    except json.JSONDecodeError as exc:
        json.dump(
            {
                "contract": "riaguard.cli.v1",
                "ok": False,
                "op": None,
                "engine": "fake",
                "version": "test",
                "error": {"type": "bad_request", "message": str(exc)},
            },
            sys.stdout,
        )
        return 2
    op = req.get("op")
    if op == "metrics.sharpe":
        value = float(sum(req.get("args", {}).get("returns") or []))
        body = {
            "contract": "riaguard.cli.v1",
            "ok": True,
            "op": op,
            "engine": "fake",
            "version": "test",
            "result": {"value": value},
        }
        json.dump(body, sys.stdout)
        return 0
    if op == "fail":
        json.dump(
            {
                "contract": "riaguard.cli.v1",
                "ok": False,
                "op": op,
                "engine": "fake",
                "version": "test",
                "error": {"type": "value_error", "message": "forced failure"},
            },
            sys.stdout,
        )
        return 1
    json.dump(
        {
            "contract": "riaguard.cli.v1",
            "ok": False,
            "op": op,
            "engine": "fake",
            "version": "test",
            "error": {"type": "unsupported_op", "message": "unknown"},
        },
        sys.stdout,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
