# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""End-to-end runs of both scenarios on both CLIs, plus compare mode."""

from __future__ import annotations

import json
import os

import pytest

from riaguard_sims.cli import compare_scenario
from riaguard_sims.config import Config, parse_command
from riaguard_sims.render import render_markdown
from riaguard_sims.scenarios import run_scenario

pytestmark = pytest.mark.e2e


def _command(env_name: str, default: str) -> list[str]:
    return parse_command(os.environ.get(env_name) or default)


@pytest.fixture(scope="module")
def config() -> Config:
    return Config(
        "python",
        _command("RIAGUARD_SIMS_PYTHON", "/tmp/sims-venv/bin/python -m riaguard"),
        _command("RIAGUARD_SIMS_RUST", "/tmp/riaguard-rust/bin/riaguard"),
    )


def _assert_story(result, engine: str) -> None:
    assert result.engine_name == engine
    assert all(step.response.get("ok") for step in result.steps)
    assert all(step.response.get("engine") == engine for step in result.steps)
    markdown = render_markdown(result)
    assert "Not financial advice" in markdown
    assert "never place trades" in markdown
    assert result.highlights["alert_count"] >= 1
    first = result.highlights["first_alert"]
    assert json.dumps(first["score"]) in markdown
    assert json.dumps(first["threshold"]) in markdown
    assert json.dumps(first["from"]) in markdown
    assert "No order was placed." in markdown
    assert "What to consider next" in markdown


def test_business_on_python_and_rust_and_compare(config: Config):
    reference, report = compare_scenario("business", config)
    _assert_story(reference, "python")
    rust_result = run_scenario("business", config.client("rust"))
    _assert_story(rust_result, "rust")
    assert report["ok"], _failure(report)
    assert report["differed"] == 0
    assert report["matched"] >= 20
    offline = reference.steps[0]
    assert offline.op == "data.fetch"
    assert offline.response["result"]["source"] == "synthetic (network disabled)"


def test_retiree_on_python_and_rust_and_compare(config: Config):
    reference, report = compare_scenario("retiree", config)
    _assert_story(reference, "python")
    rust_result = run_scenario("retiree", config.client("rust"))
    _assert_story(rust_result, "rust")
    assert report["ok"], _failure(report)
    assert report["differed"] == 0
    assert "pbo" in reference.highlights
    markdown = render_markdown(reference)
    assert json.dumps(reference.highlights["pbo"]["pbo"]) in markdown
    assert reference.highlights["chrono_ending_wealth"] != reference.highlights["reversed_ending_wealth"]


def _failure(report: dict) -> str:
    bad = [row for row in report["steps"] if not row["match"]]
    return json.dumps(bad[:3], indent=2)[:4000]
