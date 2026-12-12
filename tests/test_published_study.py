# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""The published study keeps every failure, and a small live run repeats."""

import base64
import gzip
import json
import os
from pathlib import Path

import pytest

from riaguard_sims.client import EngineClient
from riaguard_sims.config import parse_command
from riaguard_sims.report import summaries_differ
from riaguard_sims.rule import load_rule
from riaguard_sims.study import run_study

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "examples" / "study" / "explorer.html"


def _load():
    assert HTML.is_file(), "run riaguard-sims study before this test"
    text = HTML.read_text(encoding="utf-8")
    start = text.index('<script type="text/plain" id="boot">') + len('<script type="text/plain" id="boot">')
    end = text.index("</script>", start)
    raw = gzip.decompress(base64.b64decode(text[start:end].strip()))
    return json.loads(raw)


def test_published_holdout_covers_extremes_and_stamps_the_freeze():
    payload = _load()
    assert payload["freeze_commit"] == "9aeb2f31a5a28d014b3221a61abb0896c35e819f"
    assert payload["selection_seed"] == 30100000
    assert payload["holdout_seed"] == 40100000
    assert payload["default_rule"] == "fixed_share_on_direction"
    assert "fixed_share_on_direction" in payload["rule_order"]
    assert len(payload["rule_order"]) >= 5
    for scenario in ("business", "retiree"):
        assert [row["rule"] for row in payload["table"][scenario]] == list(payload["rule_order"])
        for rule_id in payload["rule_order"]:
            block = payload["rules"][rule_id][scenario]
            random_rows = [row for row in block["summaries"] if row["kind"] == "random"]
            historical = [row for row in block["summaries"] if row["kind"] == "historical"]
            assert len(random_rows) == 1000
            assert len(historical) == 3
            stored = set(block["timelines"])
            for row in historical:
                assert row["id"] in stored
                assert row["series_label"] == "synthetic stand-in"
            for row in block["summaries"]:
                if row["ruin_base"] or row["ruin_rule"]:
                    assert row["id"] in stored
            worst = sorted(random_rows, key=lambda row: row["ending_gap"])[:40]
            for row in worst:
                assert row["id"] in stored
    text = HTML.read_text(encoding="utf-8")
    assert "http://" not in text
    assert "https://" not in text
    assert "docs/ANALYSIS_REPORT.md" in text


@pytest.mark.e2e
def test_live_paths_repeat_and_match_across_engines():
    rule = json.loads(json.dumps(load_rule()))
    rule["random_paths"]["count"] = 2
    py = EngineClient("python", parse_command(os.environ.get("RIAGUARD_SIMS_PYTHON", "/tmp/sims-venv/bin/python -m riaguard")))
    rust = EngineClient("rust", parse_command(os.environ.get("RIAGUARD_SIMS_RUST", "/tmp/riaguard-rust/bin/riaguard")))
    first = run_study(rust, "business", paths=2, workers=2, rule=rule)
    second = run_study(rust, "business", paths=2, workers=2, rule=rule)
    assert summaries_differ(first["summaries"], second["summaries"]) == []
    python_run = run_study(py, "business", paths=2, workers=2, rule=rule)
    assert summaries_differ(python_run["summaries"], first["summaries"]) == []
