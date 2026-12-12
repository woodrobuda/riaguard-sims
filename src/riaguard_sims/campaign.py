# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Score frozen rules on the holdout seed and the synthetic stress windows."""

from __future__ import annotations

import json
from pathlib import Path

from riaguard_sims.client import EngineClient
from riaguard_sims.portfolio import simple_returns
from riaguard_sims.rule import constant_weights, label_pair, load_rule, run_arm, target_weights
from riaguard_sims.rules_apply import count_moves, load_named_rule, weights_for_point
from riaguard_sims.selection import FAST_SIGNAL, load_protocol
from riaguard_sims.study import (
    _compact_alerts,
    group_stats,
    historical_specs,
    inflation_index,
    load_market,
    local_drawdown,
    random_specs,
    select_timelines,
    trailing_vol,
)

FROZEN_PATH = Path(__file__).resolve().parents[2] / "config" / "rules_frozen.json"


def load_frozen() -> dict:
    if not FROZEN_PATH.is_file():
        raise FileNotFoundError("config/rules_frozen.json is missing")
    return json.loads(FROZEN_PATH.read_text(encoding="utf-8"))


def _point(rule: dict, point_id: str) -> dict:
    for point in rule["grid"]:
        if point["id"] == point_id:
            return point
    raise KeyError(point_id)


def _attach(client, rows, signal, field, workers, scenario):
    jobs = [{
        "key": row["id"],
        "op": "explain.alerts",
        "args": {
            "symbol": "RESERVES" if scenario == "business" else "PORTFOLIO",
            "close": row["close"],
            "index": row["index"],
            "signal": signal,
            "lookback_inputs": 3,
        },
    } for row in rows]
    found = client.map_calls(jobs, workers)
    for row in rows:
        row[field] = _compact_alerts(found[row["id"]]["result"]["alerts"], row["index"])


def prepare_rows(client, scenario, specs, workers) -> list[dict]:
    for spec in specs:
        spec["scenario"] = scenario
    loaded = load_market(client, specs, workers)
    _attach(client, loaded, {"name": "ema_cross", "params": [20, 80]}, "alerts", workers, scenario)
    _attach(client, loaded, FAST_SIGNAL, "fast_alerts", workers, scenario)
    reference = load_rule()
    rows = []
    for row in loaded:
        risky = simple_returns(row["close"])
        baseline = run_arm(risky, constant_weights(len(risky), reference, scenario), reference, scenario, charge_costs=False)
        base_dd = local_drawdown(baseline["returns"])
        rows.append({
            **row,
            "risky": risky,
            "baseline": baseline,
            "base_dd": base_dd,
            "baseline_maxdd": min(base_dd) if base_dd else 0.0,
        })
    return rows


def _finish(row, weights, rule, scenario, rule_id, point_id):
    arm = run_arm(row["risky"], weights, rule, scenario, charge_costs=True)
    rule_dd = local_drawdown(arm["returns"])
    moves, turnover = count_moves(weights)
    labels = label_pair(row["baseline"], arm, row["baseline_maxdd"], min(rule_dd) if rule_dd else 0.0)
    base_dd = row["base_dd"]
    middle = min(range(len(base_dd)), key=lambda i: base_dd[i])
    summary = {
        "id": row["id"],
        "kind": row["kind"],
        "name": row.get("name", row["id"]),
        "scenario": scenario,
        "regime": row.get("regime", "single"),
        "rule": rule_id,
        "point": point_id,
        "seed": row.get("seed"),
        "middle_bar": middle,
        "middle_date": row["index"][middle],
        "alert_count": len(row["alerts"]),
        "moves": moves,
        "turnover": turnover,
        "series_label": "synthetic stand-in" if row["kind"] == "historical" else "seeded random path",
        **labels,
        "runway_start_base": row["baseline"]["runway"][0],
        "runway_start_rule": arm["runway"][0],
        "runway_middle_base": row["baseline"]["runway"][middle],
        "runway_middle_rule": arm["runway"][middle],
        "wealth_start_base": row["baseline"]["wealth"][0],
        "wealth_start_rule": arm["wealth"][0],
        "wealth_middle_base": row["baseline"]["wealth"][middle],
        "wealth_middle_rule": arm["wealth"][middle],
        "maxdd_to_middle_base": min(base_dd[: middle + 1]),
        "maxdd_to_middle_rule": min(rule_dd[: middle + 1]),
    }
    if row["kind"] == "historical":
        summary["data_note"] = row.get("data_note")
        summary["stress_start"] = row.get("stress_start")
        summary["stress_end"] = row.get("stress_end")
    timeline = {
        "id": row["id"],
        "rule": rule_id,
        "index": row["index"],
        "wealth_base": row["baseline"]["wealth"],
        "wealth_rule": arm["wealth"],
        "drawdown_base": base_dd,
        "drawdown_rule": rule_dd,
        "runway_base": row["baseline"]["runway"],
        "runway_rule": arm["runway"],
        "volatility": trailing_vol(row["risky"], 21, 252),
        "withdrawal": row["baseline"]["withdrawal"],
        "inflation": inflation_index(len(row["risky"]), 0.025, 252),
        "input_cost": row.get("input_close"),
        "alerts": row["alerts"],
        "stress_start": row.get("stress_start"),
        "stress_end": row.get("stress_end"),
        "middle_bar": middle,
        "series_label": summary["series_label"],
    }
    return {"summary": summary, "timeline": timeline}


def score_reference(rows, scenario):
    reference = load_rule()
    return [
        _finish(row, target_weights(len(row["risky"]), row["alerts"], row["index"], reference, scenario), reference, scenario, reference["id"], "registered")
        for row in rows
    ]


def score_point(rows, scenario, rule, point):
    return [
        _finish(
            row,
            weights_for_point(rule, point, len(row["risky"]), row["alerts"], row["index"], row["risky"], row.get("fast_alerts") or [], scenario),
            rule,
            scenario,
            rule["id"],
            point["id"],
        )
        for row in rows
    ]


def pack_records(records, extra_cap):
    # Cap stored timelines: every historical and ruin path, the worst 40 gaps, and 8 best.
    summaries = [rec["summary"] for rec in records]
    by_id = {rec["summary"]["id"]: rec["timeline"] for rec in records}
    keep = set()
    for rec in records:
        row = rec["summary"]
        if row["kind"] == "historical" or row["ruin_base"] or row["ruin_rule"]:
            keep.add(row["id"])
    random_rows = [rec for rec in records if rec["summary"]["kind"] == "random"]
    random_rows.sort(key=lambda rec: rec["summary"]["ending_gap"])
    for rec in random_rows[:40]:
        keep.add(rec["summary"]["id"])
    for rec in random_rows[-8:]:
        keep.add(rec["summary"]["id"])
    timelines = {path_id: by_id[path_id] for path_id in keep}
    stats = group_stats([row for row in summaries if row["kind"] == "random"])
    moves = [row["moves"] for row in summaries if row["kind"] == "random"]
    turns = [row["turnover"] for row in summaries if row["kind"] == "random"]
    if moves:
        from riaguard_sims.study import percentile
        stats["moves_median"] = percentile(moves, 0.5)
        stats["turnover_median"] = percentile(turns, 0.5)
    return {
        "summaries": summaries,
        "timelines": timelines,
        "stats_random": stats,
        "stats_historical": group_stats([row for row in summaries if row["kind"] == "historical"]),
        "stored_timeline_ids": sorted(timelines),
    }


def holdout_rule_copy(reference: dict, protocol: dict) -> dict:
    rule = json.loads(json.dumps(reference))
    rule["random_paths"]["seed"] = protocol["holdout_seed"]
    rule["random_paths"]["count"] = protocol["holdout_paths"]
    return rule


def run_holdout(client: EngineClient, workers: int = 8) -> dict:
    protocol = load_protocol()
    frozen = load_frozen()
    if frozen["selection_seed"] == frozen["holdout_seed"]:
        raise ValueError("seeds are not disjoint")
    reference = load_rule()
    seeded = holdout_rule_copy(reference, protocol)
    out = {"protocol": protocol, "frozen": frozen, "engine": client.name, "rules": {}}
    for scenario in ("business", "retiree"):
        print(f"holdout prepare {scenario}", flush=True)
        specs = historical_specs(reference, scenario) + random_specs(seeded, scenario, protocol["holdout_paths"])
        rows = prepare_rows(client, scenario, specs, workers)
        bundles = {}
        print(f"score reference {scenario}", flush=True)
        bundles[reference["id"]] = pack_records(score_reference(rows, scenario), 8)
        for rule_id, point_id in frozen["chosen"].items():
            rule = load_named_rule(rule_id)
            point = _point(rule, point_id)
            print(f"score {rule_id} {point_id} {scenario}", flush=True)
            bundles[rule_id] = pack_records(score_point(rows, scenario, rule, point), 8)
        out["rules"][scenario] = bundles
    return out


RULE_ORDER = (
    "fixed_share_on_direction",
    "gradual_steps",
    "vol_scaled",
    "timed_reentry",
    "severity_gate",
)

DATA_RECORD = {
    "status": "synthetic stand-in",
    "retrieval_date": "2026-12-12",
    "decision": (
        "No candidate series had terms that clearly allow this private repository to keep a copy. "
        "The Ken French data library is copyrighted by Eugene F. Fama and Kenneth R. French and is built from CRSP. "
        "Robert Shiller's monthly U.S. stock file is offered as a download for his books, the price series is an S&P average, "
        "and the page states no redistribution license. FRED's SP500 series is copyrighted by S&P Dow Jones Indices, "
        "which prohibits reproduction without its prior written permission, and FRED's own terms say the St. Louis Fed "
        "cannot give permission for a copyrighted series. The stress windows therefore stay synthetic stand-ins."
    ),
    "sources": [
        {
            "name": "FRED SP500",
            "url": "https://fred.stlouisfed.org/series/SP500",
            "terms": (
                "Notes on the series, read 2026-12-12: Copyright S&P Dow Jones Indices LLC. "
                "Reproduction of S&P 500 in any form is prohibited except with the prior written permission of S&P. "
                "FRED legal terms (https://fred.stlouisfed.org/legal) say a copyrighted series may be used for personal "
                "non-commercial use without the owner's permission, and that the Bank cannot grant that permission."
            ),
            "used": False,
        },
        {
            "name": "Ken French data library",
            "url": "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html",
            "terms": (
                "Page footer, read 2026-12-12: Copyright Eugene F. Fama and Kenneth R. French. "
                "The U.S. series are generated from CRSP files. The page does not grant redistribution into another repository."
            ),
            "used": False,
        },
        {
            "name": "Robert Shiller online data",
            "url": "http://www.econ.yale.edu/~shiller/data.htm",
            "terms": (
                "Page text, read 2026-12-12: monthly U.S. stock prices, dividends, and earnings are available for download. "
                "Prices are monthly averages of daily closing prices from the sources in Shiller's books. "
                "The page does not state a license that allows redistribution."
            ),
            "used": False,
        },
    ],
}


def _ordered_ids(bundles: dict) -> list[str]:
    ordered = [rule_id for rule_id in RULE_ORDER if rule_id in bundles]
    ordered.extend(rule_id for rule_id in bundles if rule_id not in ordered)
    return ordered


def explorer_payload(holdout: dict, freeze_commit: str) -> dict:
    from riaguard_sims.report import DISCLAIMER

    protocol = holdout["protocol"]
    rules: dict[str, dict] = {}
    table: dict[str, list] = {"business": [], "retiree": []}
    for scenario, bundles in holdout["rules"].items():
        for rule_id in _ordered_ids(bundles):
            block = bundles[rule_id]
            rules.setdefault(rule_id, {})[scenario] = {
                "summaries": block["summaries"],
                "timelines": block["timelines"],
                "stats_random": block["stats_random"],
                "stats_historical": block["stats_historical"],
                "stored_timeline_ids": block["stored_timeline_ids"],
            }
            stats = block["stats_random"]
            point = next(row["point"] for row in block["summaries"] if row["kind"] == "random")
            table[scenario].append({
                "rule": rule_id,
                "point": point,
                "helped_rate": stats["helped_rate"],
                "hurt_rate": stats["hurt_rate"],
                "ending_gap": stats["ending_gap"],
                "maxdd_rule": stats["maxdd_rule"],
                "maxdd_base": stats["maxdd_base"],
                "ruin_rule_rate": stats["ruin_rule_rate"],
                "moves_median": stats.get("moves_median", 0),
            })
    return {
        "disclaimer": DISCLAIMER,
        "default_rule": "fixed_share_on_direction",
        "rule_order": [rule_id for rule_id in RULE_ORDER if rule_id in rules],
        "rules": rules,
        "table": table,
        "selection_seed": protocol["selection_seed"],
        "holdout_seed": protocol["holdout_seed"],
        "freeze_commit": freeze_commit,
        "engine": holdout["engine"],
        "storage": {
            "summaries": "every path, for every rule, including losers",
            "full_timelines": (
                "For each rule: every synthetic stress window, every ruin path, "
                "the 40 random paths with the lowest ending gap, and the 8 with the highest. "
                "Timeline series in the HTML file are rounded. Summary statistics are not."
            ),
            "series_label": "synthetic stand-in",
        },
    }


_BRIEF_KEYS = (
    "id", "kind", "name", "ending_gap", "ending_base", "ending_rule",
    "maxdd_base", "maxdd_rule", "helped", "hurt", "tie",
    "milder_drawdown", "worse_drawdown", "ruin_base", "ruin_rule",
    "moves", "turnover", "alert_count", "series_label",
)


def _brief(summary: dict) -> dict:
    return {key: summary[key] for key in _BRIEF_KEYS if key in summary}


def _examples(block: dict) -> dict:
    random_rows = [row for row in block["summaries"] if row["kind"] == "random"]
    worst = min(random_rows, key=lambda row: row["ending_gap"])
    best = max(random_rows, key=lambda row: row["ending_gap"])
    historical = [_brief(row) for row in block["summaries"] if row["kind"] == "historical"]
    return {"worst": _brief(worst), "best": _brief(best), "historical": historical}


def _loss_chart(holdout: dict) -> dict | None:
    scenario = "business"
    rule_id = "fixed_share_on_direction"
    block = holdout["rules"][scenario][rule_id]
    random_rows = [row for row in block["summaries"] if row["kind"] == "random"]
    worst = min(random_rows, key=lambda row: row["ending_gap"])
    timeline = block["timelines"].get(worst["id"])
    if timeline is None:
        return None
    return {
        "scenario": scenario,
        "rule": rule_id,
        "summary": _brief(worst),
        "timeline": {
            "index": timeline["index"],
            "wealth_base": timeline["wealth_base"],
            "wealth_rule": timeline["wealth_rule"],
            "alerts": [],
        },
    }


def report_results(holdout: dict, frozen: dict, freeze_commit: str, compare: dict) -> dict:
    from riaguard_sims.pin import RIAGUARD_COMMIT
    from riaguard_sims.report import DISCLAIMER
    from riaguard_sims.rule import RULE_COMMIT, load_rule
    from riaguard_sims.rules_apply import PRE_REGISTRATION

    reference = load_rule()
    costs = reference["costs"]
    protocol = holdout["protocol"]
    rules: dict[str, dict] = {}
    for scenario, bundles in holdout["rules"].items():
        rules[scenario] = {}
        for rule_id in _ordered_ids(bundles):
            block = bundles[rule_id]
            point = next(row["point"] for row in block["summaries"])
            commit = RULE_COMMIT if rule_id == reference["id"] else PRE_REGISTRATION[rule_id]
            rules[scenario][rule_id] = {
                "point": point,
                "commit": commit,
                "stats_random": block["stats_random"],
                "stats_historical": block["stats_historical"],
                "examples": _examples(block),
            }
    selection = []
    for row in frozen.get("selection", []):
        selection.append({
            "rule": row["rule"],
            "point": row["point"],
            "chosen": frozen["chosen"].get(row["rule"]) == row["point"],
            "score": row["score"],
            "median_gap": row["median_gap"],
        })
    return {
        "disclaimer": DISCLAIMER,
        "published_engine": holdout["engine"],
        "selection_seed": protocol["selection_seed"],
        "holdout_seed": protocol["holdout_seed"],
        "selection_paths": protocol["selection_paths"],
        "holdout_paths": protocol["holdout_paths"],
        "n_bars": protocol["n_bars"],
        "start": protocol["start"],
        "freeze_commit": freeze_commit,
        "riaguard_commit": RIAGUARD_COMMIT,
        "pre_registration": {reference["id"]: RULE_COMMIT, **PRE_REGISTRATION},
        "chosen": frozen["chosen"],
        "selection": selection,
        "economics": {
            "cash_annual_rate": reference["cash_annual_rate"],
            "cost_bps": costs["commission_bps"] + costs["half_spread_bps"] + costs["slippage_bps"],
            "delay_bars": reference["delay_bars"],
            "periods_per_year": reference["periods_per_year"],
            "business_wealth": reference["business"]["starting_wealth"],
            "business_weight": reference["business"]["starting_risky_weight"],
            "business_outflow": reference["business"]["monthly_outflow"],
            "retiree_wealth": reference["retiree"]["starting_wealth"],
            "retiree_weight": reference["retiree"]["starting_risky_weight"],
            "retiree_withdrawal": reference["retiree"]["annual_withdrawal"],
        },
        "data": DATA_RECORD,
        "engines": compare,
        "timeline_cap": (
            "Headline medians use every path. Opening a chart is limited to the stored timelines "
            "so the one-file explorer stays a single document."
        ),
        "rules": rules,
        "charts": {"loss": _loss_chart(holdout)},
    }


def compare_holdouts(left: dict, right: dict) -> list[str]:
    from riaguard_sims.report import summaries_differ

    problems = []
    for scenario, bundles in left["rules"].items():
        for rule_id, block in bundles.items():
            other = right["rules"][scenario][rule_id]
            for item in summaries_differ(block["summaries"], other["summaries"]):
                problems.append(f"{scenario} {rule_id} {item}")
                if len(problems) > 30:
                    return problems
            right_by_id = {row["id"]: row for row in other["summaries"]}
            for row in block["summaries"]:
                match = right_by_id[row["id"]]
                if row["moves"] != match["moves"]:
                    problems.append(f"{scenario} {rule_id} {row['id']} moves {row['moves']} vs {match['moves']}")
                    if len(problems) > 30:
                        return problems
    return problems


