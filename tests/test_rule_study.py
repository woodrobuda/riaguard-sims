# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""The pre-registered rule is unchanged, and the bookkeeping matches the text."""

import json
import subprocess
from pathlib import Path

from riaguard_sims.explorer_data import filter_rows, missing_failure_timelines, sort_rows
from riaguard_sims.rule import RULE_COMMIT, load_rule, run_arm, target_weights
from riaguard_sims.stress import all_stress_paths

ROOT = Path(__file__).resolve().parents[1]


def test_rule_files_match_the_preregistration_commit():
    for rel in ("config/response_rule.json", "docs/RESPONSE_RULE.md"):
        committed = subprocess.check_output(
            ["git", "show", f"{RULE_COMMIT}:{rel}"], cwd=ROOT, text=True,
        )
        current = (ROOT / rel).read_text(encoding="utf-8")
        assert current == committed


def test_down_alert_cuts_the_risky_weight_on_the_next_bar():
    rule = load_rule()
    index = ["2020-01-01T00:00:00+00:00", "2020-01-02T00:00:00+00:00", "2020-01-03T00:00:00+00:00"]
    alerts = [{"ts": index[0], "crossed": "down", "from": 1, "to": -1}]
    weights = target_weights(3, alerts, index, rule, "retiree")
    assert weights == [1.0, 0.5, 0.5]


def test_missed_rebound_is_labeled_hurt_with_a_milder_drop():
    """A down alert before a rebound leaves half the rebound on the table."""
    rule = load_rule()
    index = [f"2020-01-0{i}T00:00:00+00:00" for i in (1, 2, 3)]
    alerts = [{"ts": index[0], "crossed": "down"}]
    returns = [0.0, -0.2, 0.5]
    base = run_arm(returns, [1, 1, 1], rule, "business", charge_costs=False)
    ruled = run_arm(returns, target_weights(3, alerts, index, rule, "business"), rule, "business", charge_costs=False)
    assert ruled["ending"] < base["ending"]
    assert min(ruled["wealth"]) > min(base["wealth"])


def test_stress_windows_hit_the_published_decline():
    for path in all_stress_paths():
        assert abs(path["realized_peak_to_trough"] - path["target_drawdown"]) < 1e-9
        assert path["index"][path["peak_bar"]].startswith(path["peak"])
        assert path["index"][path["trough_bar"]].startswith(path["trough"])


def test_filters_and_failure_coverage():
    rows = [
        {"id": "a", "kind": "random", "hurt": True, "helped": False, "ruin_base": False, "ruin_rule": False,
         "worse_drawdown": False, "ending_gap": -5, "maxdd_base": -0.2, "maxdd_rule": -0.1,
         "ending_base": 1, "ending_rule": 1, "maxdd_gap": 0.1, "alert_count": 2},
        {"id": "b", "kind": "random", "hurt": False, "helped": True, "ruin_base": True, "ruin_rule": False,
         "worse_drawdown": False, "ending_gap": 3, "maxdd_base": -0.4, "maxdd_rule": -0.2,
         "ending_base": 1, "ending_rule": 1, "maxdd_gap": 0.2, "alert_count": 1},
        {"id": "h", "kind": "historical", "hurt": False, "helped": True, "ruin_base": False, "ruin_rule": True,
         "worse_drawdown": True, "ending_gap": 1, "maxdd_base": -0.1, "maxdd_rule": -0.3,
         "ending_base": 1, "ending_rule": 1, "maxdd_gap": -0.2, "alert_count": 4},
    ]
    assert [row["id"] for row in filter_rows(rows, "hurt")] == ["a"]
    assert [row["id"] for row in filter_rows(rows, "ruin")] == ["b", "h"]
    assert [row["id"] for row in sort_rows(filter_rows(rows, "all"), "ending_gap")][0] == "a"
    missing = missing_failure_timelines(rows, {"a", "b"})
    assert missing == ["h"]
    assert json.loads((ROOT / "config" / "response_rule.json").read_text(encoding="utf-8"))["shift_share"] == 0.5
