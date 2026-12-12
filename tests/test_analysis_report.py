# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""The analysis report repeats the results JSON, and the seeds stay disjoint."""

import json
import subprocess
import zipfile
from pathlib import Path

from riaguard_sims.analysis import money, render_analysis, write_analysis
from riaguard_sims.rule import RULE_COMMIT, load_rule
from riaguard_sims.rules_apply import PRE_REGISTRATION
from riaguard_sims.selection import load_protocol

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_COMMIT = "3b3160b22e02242f2079f8395a778b036624c37a"


def _git_show(commit: str, rel: str) -> str:
    return subprocess.check_output(["git", "show", f"{commit}:{rel}"], cwd=ROOT, text=True)


def test_alternative_rule_files_match_their_preregistration_commits():
    for rule_id, commit in PRE_REGISTRATION.items():
        for rel in (f"config/rules/{rule_id}.json", f"docs/rules/{rule_id}.md"):
            assert (ROOT / rel).read_text(encoding="utf-8") == _git_show(commit, rel)


def test_selection_protocol_matches_the_seed_correction_commit():
    for rel in ("config/rule_selection.json", "docs/RULE_SELECTION.md"):
        assert (ROOT / rel).read_text(encoding="utf-8") == _git_show(PROTOCOL_COMMIT, rel)


def test_frozen_points_belong_to_the_preregistered_grids():
    frozen = json.loads((ROOT / "config" / "rules_frozen.json").read_text(encoding="utf-8"))
    assert frozen["selection_seed"] == 30100000
    assert frozen["holdout_seed"] == 40100000
    assert frozen["rust_chosen_matches"] is True
    from riaguard_sims.rules_apply import load_named_rule
    for rule_id, point in frozen["chosen"].items():
        grid = {item["id"] for item in load_named_rule(rule_id)["grid"]}
        assert point in grid
        committed = json.loads(_git_show(PRE_REGISTRATION[rule_id], f"config/rules/{rule_id}.json"))
        assert point in {item["id"] for item in committed["grid"]}
    protocol = load_protocol()
    published = load_rule()["random_paths"]
    selection = range(protocol["selection_seed"], protocol["selection_seed"] + protocol["selection_paths"])
    holdout = range(protocol["holdout_seed"], protocol["holdout_seed"] + protocol["holdout_paths"])
    original = range(published["seed"], published["seed"] + published["count"])
    assert set(selection).isdisjoint(holdout)
    assert set(selection).isdisjoint(original)
    assert set(holdout).isdisjoint(original)
    assert protocol["selection_seed"] == 30100000
    assert protocol["holdout_seed"] == 40100000
    assert RULE_COMMIT == "19d9d37b3c44bff0382aed079de221f173ea207a"


def _stats(median: float) -> dict:
    return {
        "n": 10,
        "helped": 4,
        "hurt": 6,
        "tie": 0,
        "helped_rate": 0.4,
        "hurt_rate": 0.6,
        "ruin_base": 0,
        "ruin_rule": 1,
        "ruin_base_rate": 0.0,
        "ruin_rule_rate": 0.1,
        "ending_gap": {"median": median, "p10": median - 50, "p90": median + 80},
        "maxdd_rule": {"median": -0.11},
        "maxdd_base": {"median": -0.22},
        "milder_drawdown": 7,
        "hurt_and_milder_drawdown": 3,
        "moves_median": 5,
        "turnover_median": 0.35,
    }


def _path(path_id: str, gap: float, hurt: bool) -> dict:
    return {
        "id": path_id,
        "ending_gap": gap,
        "moves": 4,
        "turnover": 0.2,
        "alert_count": 3,
        "maxdd_rule": -0.1,
        "maxdd_base": -0.25,
        "hurt": hurt,
        "helped": not hurt,
        "milder_drawdown": True,
        "worse_drawdown": False,
        "ruin_rule": False,
        "ruin_base": False,
    }


def _historical(path_id: str, name: str, gap: float) -> dict:
    return {
        "id": path_id,
        "name": name,
        "ending_gap": gap,
        "hurt": gap < 0,
        "helped": gap > 0,
        "maxdd_rule": -0.3,
        "maxdd_base": -0.49,
    }


def _block(point: str, median: float) -> dict:
    return {
        "point": point,
        "commit": "abc",
        "stats_random": _stats(median),
        "stats_historical": _stats(median / 2),
        "examples": {
            "worst": _path("r0007", -4321, True),
            "best": _path("r0003", 1500, False),
            "historical": [
                _historical("h-2000", "2000-2002", -800),
                _historical("h-2008", "2008-2009", 1200),
                _historical("h-2022", "2022", 400),
            ],
        },
    }


def _fixture() -> dict:
    points = {
        "fixed_share_on_direction": "registered",
        "gradual_steps": "step25_floor0",
        "vol_scaled": "vol15_w63",
        "timed_reentry": "limit42",
        "severity_gate": "thr02",
    }
    medians = {
        "fixed_share_on_direction": -16000,
        "gradual_steps": -4000,
        "vol_scaled": 2500,
        "timed_reentry": -9000,
        "severity_gate": -1000,
    }
    rules = {
        scenario: {
            rule_id: _block(points[rule_id], medians[rule_id] if scenario == "business" else medians[rule_id] - 500)
            for rule_id in points
        }
        for scenario in ("business", "retiree")
    }
    return {
        "disclaimer": "Not financial advice. This report compares a pre-registered illustration with a baseline that ignores alerts.",
        "published_engine": "python",
        "selection_seed": 30100000,
        "holdout_seed": 40100000,
        "selection_paths": 200,
        "holdout_paths": 1000,
        "n_bars": 504,
        "start": "2016-01-04",
        "freeze_commit": "0123456789abcdef0123456789abcdef01234567",
        "riaguard_commit": "e0bf58eeb3cf6dda26407eb0ea721ce2137772c6",
        "pre_registration": {
            "fixed_share_on_direction": RULE_COMMIT,
            **PRE_REGISTRATION,
        },
        "chosen": {rule_id: point for rule_id, point in points.items() if rule_id != "fixed_share_on_direction"},
        "selection": [
            {
                "rule": "gradual_steps",
                "point": "step25_floor0",
                "chosen": True,
                "score": -1000,
                "median_gap": {"business": -800, "retiree": -1200},
            }
        ],
        "economics": {
            "cash_annual_rate": 0.02,
            "cost_bps": 4,
            "delay_bars": 1,
            "periods_per_year": 252,
            "business_wealth": 600000,
            "business_weight": 0.7,
            "business_outflow": 22000,
            "retiree_wealth": 800000,
            "retiree_weight": 1.0,
            "retiree_withdrawal": 36000,
        },
        "data": {
            "status": "synthetic stand-in",
            "retrieval_date": "2026-12-12",
            "decision": "No candidate series had terms that clearly allow a copy in this private repository.",
            "sources": [
                {
                    "name": "FRED SP500",
                    "url": "https://fred.stlouisfed.org/series/SP500",
                    "terms": "Copyrighted. Not used.",
                    "used": False,
                }
            ],
        },
        "engines": {"compare_ok": True, "differences": []},
        "timeline_cap": "Summaries cover every path.",
        "rules": rules,
        "charts": {
            "loss": {
                "scenario": "business",
                "rule": "fixed_share_on_direction",
                "summary": {"id": "r0007", "ending_gap": -4321, "maxdd_rule": -0.1, "maxdd_base": -0.25},
                "timeline": {"wealth_base": [100, 90, 80], "wealth_rule": [100, 95, 88]},
            }
        },
    }


def test_report_numbers_match_the_results_json(tmp_path):
    results = _fixture()
    written = write_analysis(results, tmp_path)
    markdown = written["markdown"].read_text(encoding="utf-8")
    assert markdown == render_analysis(results)
    assert money(-16000) in markdown
    assert money(2500) in markdown
    assert "0123456789abcdef0123456789abcdef01234567" in markdown
    assert "30100000" in markdown
    assert "40100000" in markdown
    assert "synthetic stand-in" in markdown
    assert "2026-12-12" in markdown
    assert RULE_COMMIT in markdown
    assert "Python and Rust produced the same path summaries" in markdown
    assert "Engine check: difference list is empty." in markdown
    assert "Not financial advice" in markdown
    document = zipfile.ZipFile(written["docx"]).read("word/document.xml").decode("utf-8")
    assert money(-16000) in document
    assert "word/media/rId1.png" in zipfile.ZipFile(written["docx"]).namelist()
    pdf = written["pdf"].read_bytes()
    assert pdf.startswith(b"%PDF")
    assert money(-16000).encode("ascii") in pdf
    assert b"Engine check: difference list is empty." in pdf
    # The committed report, once present, has to match a fresh render of its JSON.
    published = ROOT / "examples" / "study" / "holdout_results.json"
    if published.is_file():
        official = json.loads(published.read_text(encoding="utf-8"))
        report = (ROOT / "docs" / "ANALYSIS_REPORT.md").read_text(encoding="utf-8")
        assert report == render_analysis(official)
        for scenario in ("business", "retiree"):
            for block in official["rules"][scenario].values():
                assert money(block["stats_random"]["ending_gap"]["median"]) in report
        docx = zipfile.ZipFile(ROOT / "docs" / "ANALYSIS_REPORT.docx").read("word/document.xml").decode("utf-8")
        assert money(official["rules"]["business"]["fixed_share_on_direction"]["stats_random"]["ending_gap"]["median"]) in docx
        pdf_bytes = (ROOT / "docs" / "ANALYSIS_REPORT.pdf").read_bytes()
        assert money(official["rules"]["retiree"]["fixed_share_on_direction"]["stats_random"]["ending_gap"]["median"]).encode("ascii") in pdf_bytes
