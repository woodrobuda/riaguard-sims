# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Render a simulation as Markdown, a terminal transcript, and JSON."""

from __future__ import annotations

import json
import shlex
from typing import Any

from riaguard_sims.session import ScenarioResult


def _summarize(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _summarize(item) for key, item in value.items()}
    if isinstance(value, list):
        if value and all(isinstance(item, (int, float)) or item is None for item in value):
            return f"<numbers len={len(value)}>"
        if len(value) > 8:
            return [_summarize(item) for item in value[:8]] + [f"... {len(value) - 8} more"]
        return [_summarize(item) for item in value]
    return value


def _result_preview(result: Any) -> Any:
    if not isinstance(result, dict):
        return _summarize(result)
    preview = {}
    for key, value in result.items():
        if isinstance(value, list) and value and isinstance(value[0], (int, float)):
            preview[key] = {
                "len": len(value),
                "first": value[0],
                "last": value[-1],
            }
        elif isinstance(value, list) and len(value) > 6:
            preview[key] = {"len": len(value), "first": _summarize(value[0])}
        elif isinstance(value, dict) and "close" in value and isinstance(value["close"], list):
            preview[key] = {
                "bars": len(value["close"]),
                "close_first": value["close"][0],
                "close_last": value["close"][-1],
            }
        else:
            preview[key] = _summarize(value)
    return preview


def render_markdown(result: ScenarioResult) -> str:
    command = shlex.join(result.engine_command)
    lines = [
        f"# {result.title}",
        "",
        result.disclaimer,
        "",
        f"**Persona.** {result.persona}",
        "",
        f"**Engine.** `{result.engine_name}` via `{command}`.",
        "",
        "**Contract.** `riaguard.cli.v1`. Each step sends one JSON request and reads one JSON response. "
        "This driver does not import riaguard.",
        "",
        "Backticked `name=value` tokens are the JSON encoding of a field from that step's CLI response, "
        "so they can be checked against `result.json`.",
        "",
    ]
    for i, step in enumerate(result.steps, start=1):
        lines.extend([
            f"## {i}. {step.title}",
            "",
            f"**Why.** {step.why}",
            "",
            f"**Call.** `{step.op}`",
            "",
            step.narrative,
            "",
        ])
    lines.extend(["## What to consider next", ""])
    for i, item in enumerate(result.considerations, start=1):
        lines.append(f"{i}. {item}")
        lines.append("")
    lines.append(
        "These considerations are educational notes on a synthetic scenario. "
        "They are not orders, not instructions to buy or sell, and not financial advice."
    )
    lines.append("")
    return "\n".join(lines)


def render_transcript(result: ScenarioResult) -> str:
    command = shlex.join(result.engine_command)
    lines = [
        f"$ riaguard-sims run {result.scenario_id} --engine {result.engine_name}",
        f"# command: {command}",
        "# Full requests and responses are in result.json. Arrays are summarized here.",
        "",
        result.disclaimer,
        "",
    ]
    for step in result.steps:
        lines.append(f"----- {step.id}  {step.op} -----")
        lines.append(f"why: {step.why}")
        request = {
            "contract": "riaguard.cli.v1",
            "op": step.op,
            "args": _summarize(step.args),
        }
        lines.append("request:")
        lines.append(json.dumps(request, indent=2, ensure_ascii=False))
        envelope = {
            "ok": step.response.get("ok"),
            "op": step.response.get("op"),
            "engine": step.response.get("engine"),
            "version": step.response.get("version"),
            "result": _result_preview(step.response.get("result")),
        }
        lines.append("response:")
        lines.append(json.dumps(envelope, indent=2, ensure_ascii=False))
        lines.append("narrative:")
        lines.append(step.narrative)
        lines.append("")
    lines.append("----- considerations -----")
    for item in result.considerations:
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def result_to_json(result: ScenarioResult) -> dict:
    return {
        "scenario": result.scenario_id,
        "title": result.title,
        "persona": result.persona,
        "engine": result.engine_name,
        "engine_command": result.engine_command,
        "engine_version": result.version,
        "contract": "riaguard.cli.v1",
        "disclaimer": result.disclaimer,
        "planning": result.planning,
        "highlights": result.highlights,
        "considerations": result.considerations,
        "steps": [
            {
                "id": step.id,
                "title": step.title,
                "why": step.why,
                "op": step.op,
                "args": step.args,
                "response": step.response,
                "narrative": step.narrative,
                "duration_ms": step.duration_ms,
            }
            for step in result.steps
        ],
    }
