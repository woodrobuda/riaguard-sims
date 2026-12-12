# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""One recorded CLI step, and the finished simulation."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable

from riaguard_sims.client import EngineClient


@dataclass
class StepRecord:
    id: str
    title: str
    why: str
    op: str
    args: dict
    response: dict
    narrative: str
    duration_ms: float


@dataclass
class ScenarioResult:
    scenario_id: str
    title: str
    persona: str
    engine_name: str
    engine_command: list[str]
    disclaimer: str
    steps: list[StepRecord]
    considerations: list[str]
    highlights: dict[str, Any]
    planning: dict[str, Any] = field(default_factory=dict)

    @property
    def version(self) -> str | None:
        if not self.steps:
            return None
        return self.steps[0].response.get("version")


class Session:
    def __init__(self, client: EngineClient):
        self.client = client
        self.steps: list[StepRecord] = []

    def call(
        self,
        step_id: str,
        title: str,
        why: str,
        op: str,
        args: dict | None,
        narrate: Callable[[dict], str],
    ) -> dict:
        payload = args or {}
        started = time.perf_counter()
        response = self.client.call(op, payload)
        elapsed = (time.perf_counter() - started) * 1000.0
        # Freeze args so a later mutation cannot change the recorded request.
        frozen = json_copy(payload)
        self.steps.append(
            StepRecord(
                id=step_id,
                title=title,
                why=why,
                op=op,
                args=frozen,
                response=response,
                narrative=narrate(response),
                duration_ms=round(elapsed, 3),
            )
        )
        return response


def json_copy(obj: dict) -> dict:
    import json

    return json.loads(json.dumps(obj))
