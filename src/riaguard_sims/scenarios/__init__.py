# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Scenario registry. Specs are fixed in this package. Prices come from the CLI."""

from __future__ import annotations

import json
from importlib import resources

from riaguard_sims.client import EngineClient
from riaguard_sims.session import ScenarioResult

DISCLAIMER = (
    "Not financial advice. This is an educational reading of synthetic analysis from "
    "riaguard. riaguard and riaguard-sims analyze and alert only. They never place "
    "trades, never connect to a broker, and never recommend a security or a transaction. "
    "The people and businesses here are fictional. No real person, account, or market "
    "data is used. Choices about real money belong with the reader and, where appropriate, "
    "a qualified adviser."
)


def load_spec(scenario_id: str) -> dict:
    name = {"business": "business.json", "retiree": "retiree.json"}.get(scenario_id)
    if name is None:
        raise KeyError(f"unknown scenario {scenario_id!r}")
    text = resources.files("riaguard_sims.specs").joinpath(name).read_text(encoding="utf-8")
    return json.loads(text)


def run_scenario(scenario_id: str, client: EngineClient) -> ScenarioResult:
    if scenario_id == "business":
        from riaguard_sims.scenarios.business import run
    elif scenario_id == "retiree":
        from riaguard_sims.scenarios.retiree import run
    else:
        raise KeyError(f"unknown scenario {scenario_id!r}")
    return run(client)
