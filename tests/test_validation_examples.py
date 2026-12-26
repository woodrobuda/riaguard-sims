# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""The validation examples cite PR #5, keep losers visible, and stay offline."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from riaguard_sims.client import EngineClient
from riaguard_sims.config import parse_command
from riaguard_sims.validation.archive import load_archive, load_prereg
from riaguard_sims.validation.report import render_example_a, render_example_b, render_validation_report

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "validation"
DOCS = ROOT / "docs"


def test_archive_matches_the_pr5_headline_figures():
    archive = load_archive()
    h = archive["headline"]
    assert archive["source"]["pull_request"] == 5
    assert abs(h["claude_selection_sharpe_0x"] - 1.53) < 0.01
    assert abs(h["claude_holdout_cagr_0x"] - 0.021) < 0.002
    assert abs(h["claude_holdout_cagr_1x"] - (-0.034)) < 0.002
    assert abs(h["claude_holdout_cagr_2x"] - (-0.086)) < 0.002
    assert abs(h["orb_holdout_cagr_0x"] - (-0.011)) < 0.002
    assert abs(h["orb_holdout_cagr_1x"] - (-0.130)) < 0.002
    assert abs(h["gemini_holdout_cagr_0x"] - 0.036) < 0.002
    assert abs(h["gemini_holdout_cagr_1x"] - (-0.005)) < 0.002
    assert abs(h["five_equal_selection_cagr_1x"] - (-0.002)) < 0.002
    assert abs(h["five_equal_holdout_cagr_1x"] - 0.007) < 0.002
    assert abs(h["grok_holdout_cagr_1x"] - 0.154) < 0.002
    assert abs(h["spy_holdout_cagr_1x"] - 0.163) < 0.002
    assert abs(h["grok_holdout_sharpe_1x"] - 0.99) < 0.01
    assert abs(h["spy_holdout_sharpe_1x"] - 0.88) < 0.01
    assert abs(h["grok_holdout_calmar_1x"] - 0.86) < 0.01
    assert abs(h["spy_holdout_calmar_1x"] - 0.48) < 0.01
    assert abs(h["pbo"] - 0.56) < 0.01
    assert abs(h["dsr_sharpe_wf"] - 0.77) < 0.01
    assert abs(h["dsr_calmar_wf"] - 0.68) < 0.01
    assert abs(h["calmar_wf_selection_calmar"] - 0.60) < 0.01
    assert abs(h["sharpe_wf_selection_calmar"] - 0.44) < 0.01
    assert h["calmar_wf_holdout_calmar"] < h["sharpe_wf_holdout_calmar"]
    assert h["calmar_wf_holdout_maxdd"] < h["sharpe_wf_holdout_maxdd"]


@pytest.mark.e2e
def test_local_fold_metrics_match_the_cli():
    from riaguard_sims.validation.local_metrics import calmar, cagr, max_drawdown, sharpe

    client = EngineClient(
        "python",
        parse_command(os.environ.get("RIAGUARD_SIMS_PYTHON", "/tmp/sims-venv/bin/python -m riaguard")),
    )
    returns = [0.01, -0.02, 0.015, -0.005, 0.003, -0.01, 0.02]
    assert abs(cagr(returns) - client.call("metrics.cagr", {"returns": returns, "periods_per_year": 252})["result"]["value"]) < 1e-12
    assert abs(max_drawdown(returns) - client.call("metrics.max_drawdown", {"returns": returns})["result"]["value"]) < 1e-12
    assert abs(calmar(returns) - client.call("metrics.calmar", {"returns": returns, "periods_per_year": 252})["result"]["value"]) < 1e-12
    assert abs(sharpe(returns) - client.call("metrics.sharpe", {"returns": returns, "periods_per_year": 252})["result"]["value"]) < 1e-12


def test_preregistration_keeps_selection_and_holdout_disjoint():
    prereg = load_prereg()
    series = prereg["example_a"]["series"]
    selection = {row["selection_seed"] for row in series.values()}
    holdout = {row["holdout_seed"] for row in series.values()}
    assert selection.isdisjoint(holdout)
    assert prereg["delay_bars"] >= 1
    assert prereg["cost_multipliers"] == [0.0, 1.0, 2.0]
    assert len(prereg["example_b"]["dsp_candidates"]) == 19
    assert 21 in prereg["example_b"]["gaps"]


def test_published_validation_artifacts_exist_and_show_losers():
    results_path = EXAMPLES / "results.json"
    html = EXAMPLES / "explorer.html"
    assert results_path.is_file()
    assert html.is_file()
    results = json.loads(results_path.read_text(encoding="utf-8"))
    text = html.read_text(encoding="utf-8")
    assert "http://" not in text
    assert "https://" not in text
    assert "Analysis, not financial advice." in text
    assert "Copyright 2026 Roy Woods" in text
    report = (DOCS / "VALIDATION_REPORT.md").read_text(encoding="utf-8")
    assert report == render_validation_report(results)
    assert "Analysis, not financial advice." in report
    assert "Copyright 2026 Roy Woods" in report
    example_a = (EXAMPLES / "EXAMPLE_A.md").read_text(encoding="utf-8")
    example_b = (EXAMPLES / "EXAMPLE_B.md").read_text(encoding="utf-8")
    assert example_a == render_example_a(results)
    assert example_b == render_example_b(results)
    assert "−3.4%" in example_a or "-3.4%" in example_a
    assert "0.56" in example_b
    for name in (
        "a_cost_drag.png",
        "a_holdout_risk_return.png",
        "a_regime_heatmap.png",
        "b_insample_vs_oos.png",
        "b_overfit_diagnostics.png",
        "b_vetting_pipeline.png",
    ):
        assert (EXAMPLES / "charts" / name).is_file()
        assert (DOCS / "validation_charts" / name).is_file()
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "examples/validation/explorer.html" in readme
    assert "docs/VALIDATION_REPORT.md" in readme
    holdout = results["example_a"]["synthetic"]["holdout"]["1.0"]["sleeves"]
    assert "clock_fx" in holdout
    assert "orb_daily" in holdout
    assert results["example_a"]["checks"]["delay_zero_rejected"] is True
    seeds_sel = set(results["example_a"]["checks"]["selection_seeds"])
    seeds_ho = set(results["example_a"]["checks"]["holdout_seeds"])
    assert seeds_sel.isdisjoint(seeds_ho)


@pytest.mark.e2e
def test_live_validation_repeats_on_python_cli():
    client = EngineClient(
        "python",
        parse_command(os.environ.get("RIAGUARD_SIMS_PYTHON", "/tmp/sims-venv/bin/python -m riaguard")),
    )
    from riaguard_sims.validation.example_a import _clock_target, _trades_per_year

    target = _clock_target(10)
    assert target[0] == 1.0 and target[1] == 0.0
    assert _trades_per_year([0.0, 1.0, 1.0, 0.0]) > 0
    prices = client.call(
        "data.synthetic_prices",
        {"n": 30, "seed": 52100001, "mu": 0.00032, "sigma": 0.011, "start": "2010-01-04"},
    )
    assert prices["ok"] is True
    delay = client.call(
        "engine.run",
        {
            "close": prices["result"]["close"],
            "index": prices["result"]["index"],
            "signal": {"name": "buy_and_hold", "params": []},
            "mode": "long_only",
            "delay": 0,
        },
        check=False,
    )
    assert delay["ok"] is False
