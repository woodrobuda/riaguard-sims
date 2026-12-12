# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Narrative and docx rendering without a CLI."""

import json
import zipfile
from pathlib import Path

from riaguard_sims.docxgen import markdown_to_docx
from riaguard_sims.formatutil import cite
from riaguard_sims.narrate import narrate_summary, quote_alert
from riaguard_sims.render import render_markdown
from riaguard_sims.session import ScenarioResult, StepRecord


def test_summary_cites_the_cli_number():
    sharpe = 0.123456789
    text = narrate_summary(
        "reserve sleeve",
        {"result": {
            "CAGR": 0.05, "vol": 0.1, "Sharpe": sharpe, "Sortino": 0.2, "Calmar": 0.4,
            "maxDD": -0.08, "maxDD_bars": 12, "hit_rate": 0.5, "PSR0": 0.6,
        }},
    )
    assert cite("Sharpe", sharpe) in text
    assert cite("maxDD", -0.08) in text
    assert "Not a forecast" not in text or "not a forecast" in text


def test_alert_quote_includes_threshold_score_and_disclaimer():
    alert = {
        "ts": "2022-02-14T00:00:00+00:00",
        "symbol": "RESERVES",
        "signal": "ema_cross(20, 80)",
        "event": "direction_change",
        "from": 0,
        "to": 1,
        "threshold": 0.0,
        "score": 0.02,
        "crossed": "up",
        "features": {"ema_fast": 10.0, "ema_slow": 9.5},
        "config_hash": "abc",
        "disclaimer": "Research alert. Not investment advice. No order was placed.",
    }
    text = quote_alert(alert)
    assert cite("score", 0.02) in text
    assert cite("threshold", 0.0) in text
    assert cite("from", 0) in text
    assert "No order was placed." in text


def test_markdown_carries_the_disclaimer_and_consideration():
    step = StepRecord(
        id="sample",
        title="Sample",
        why="To show the shape.",
        op="metrics.summary",
        args={},
        response={"ok": True, "engine": "python", "version": "0.1.0", "result": {}},
        narrative="The CLI reported `Sharpe=1.0`.",
        duration_ms=1.0,
    )
    result = ScenarioResult(
        scenario_id="business",
        title="Sample",
        persona="Fictional.",
        engine_name="python",
        engine_command=["python", "-m", "riaguard"],
        disclaimer="Not financial advice. Never places trades.",
        steps=[step],
        considerations=["Read the drawdown. Do not treat it as an order."],
        highlights={},
    )
    md = render_markdown(result)
    assert "Not financial advice" in md
    assert "`Sharpe=1.0`" in md
    assert "not orders" in md


def test_docx_contains_the_manual_text(tmp_path: Path):
    dest = tmp_path / "manual.docx"
    markdown_to_docx("# User manual\n\nNot financial advice.\n\nCopyright 2026 Roy Woods\n", dest)
    with zipfile.ZipFile(dest) as archive:
        xml = archive.read("word/document.xml").decode("utf-8")
    assert "User manual" in xml
    assert "Not financial advice." in xml
    assert "Copyright 2026 Roy Woods" in xml


def test_citation_matches_json_encoding():
    value = 0.0858663491224394
    assert json.dumps(value) in cite("maxDD", value)
