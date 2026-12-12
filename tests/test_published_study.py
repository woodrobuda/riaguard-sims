# Copyright 2026 Roy Woods
"""The published study keeps every failure, and a small live run repeats."""

import base64
import gzip
import json
import os
from pathlib import Path

import pytest

from riaguard_sims.client import EngineClient
from riaguard_sims.config import parse_command
from riaguard_sims.explorer_data import missing_failure_timelines
from riaguard_sims.report import summaries_differ
from riaguard_sims.rule import RULE_COMMIT, load_rule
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


def test_published_study_covers_failures_and_stamps_the_rule():
    payload = _load()
    assert payload["rule_commit"] == RULE_COMMIT
    assert payload["seed"] == 20261212
    assert payload["rule"]["shift_share"] == 0.5
    assert payload["rule"]["signal"] == {"name": "ema_cross", "params": [20, 80]}
    for scenario in ("business", "retiree"):
        block = payload["scenarios"][scenario]
        random_rows = [row for row in block["summaries"] if row["kind"] == "random"]
        historical = [row for row in block["summaries"] if row["kind"] == "historical"]
        assert len(random_rows) == 1000
        assert len(historical) == 3
        missing = missing_failure_timelines(block["summaries"], set(block["timelines"]))
        assert missing == []
        hurt = [row["id"] for row in block["summaries"] if row["hurt"]]
        for path_id in hurt:
            assert path_id in block["timelines"]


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
