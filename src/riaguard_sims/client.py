# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Subprocess client for the riaguard.cli.v1 JSON contract.

The client sends one JSON request on stdin and reads one JSON response on
stdout. It does not import riaguard.
"""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass


class EngineError(RuntimeError):
    """The CLI was missing, returned non-JSON, or reported ok=false."""


@dataclass
class EngineClient:
    name: str
    command: list[str]
    timeout_s: float = 180.0

    def call(self, op: str, args: dict | None = None, *, check: bool = True) -> dict:
        request = {"contract": "riaguard.cli.v1", "op": op, "args": args or {}}
        payload = json.dumps(request, ensure_ascii=False)
        env = os.environ.copy()
        # Keep the optional model layer off. An empty value is not "on".
        env["RIAGUARD_AI"] = ""
        env.pop("POLYGON_API_KEY", None)
        try:
            proc = subprocess.run(
                self.command,
                input=payload,
                text=True,
                capture_output=True,
                timeout=self.timeout_s,
                env=env,
                check=False,
            )
        except FileNotFoundError as exc:
            raise EngineError(
                f"could not start the {self.name} CLI ({self.command!r}): {exc}"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise EngineError(f"{self.name} CLI timed out on {op}") from exc
        raw = proc.stdout.strip()
        if not raw:
            raise EngineError(
                f"{self.name} CLI produced no JSON for {op} "
                f"(exit {proc.returncode}): {proc.stderr.strip()[:500]}"
            )
        try:
            body = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise EngineError(
                f"{self.name} CLI stdout was not JSON for {op}: {raw[:400]}"
            ) from exc
        if not isinstance(body, dict):
            raise EngineError(f"{self.name} CLI returned {type(body).__name__}, expected an object")
        if check and (proc.returncode != 0 or not body.get("ok")):
            err = body.get("error")
            raise EngineError(
                f"{self.name} CLI {op} failed (exit {proc.returncode}): {err}"
            )
        return body

    def map_calls(self, jobs: list[dict], workers: int = 4) -> dict:
        """Run many CLI calls. Each job has ``key``, ``op``, and ``args``."""
        from concurrent.futures import ThreadPoolExecutor

        if not jobs:
            return {}

        def run(job: dict):
            return job["key"], self.call(job["op"], job.get("args") or {})

        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            pairs = list(pool.map(run, jobs))
        return dict(pairs)
