# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Score pre-registered grids on the selection seed only.

This module refuses the holdout seed. It does not write holdout results.
"""

from __future__ import annotations

import json
from pathlib import Path

from riaguard_sims.client import EngineClient
from riaguard_sims.portfolio import simple_returns
from riaguard_sims.rule import constant_weights, load_rule, run_arm
from riaguard_sims.rules_apply import weights_for_point
from riaguard_sims.study import load_market, local_drawdown, percentile, random_specs, _compact_alerts

PROTOCOL_PATH = Path(__file__).resolve().parents[2] / "config" / "rule_selection.json"
FAST_SIGNAL = {"name": "ema_cross", "params": [10, 40]}


def load_protocol() -> dict:
    return json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))


def selection_rule(reference: dict, protocol: dict) -> dict:
    rule = json.loads(json.dumps(reference))
    if protocol["selection_seed"] == protocol["holdout_seed"]:
        raise ValueError("selection and holdout seeds must differ")
    if protocol["selection_seed"] == reference["random_paths"]["seed"]:
        raise ValueError("selection seed must not be the original published seed")
    rule["random_paths"]["seed"] = protocol["selection_seed"]
    rule["random_paths"]["count"] = protocol["selection_paths"]
    return rule


def _fetch_fast(client: EngineClient, loaded: list[dict], workers: int) -> None:
    jobs = [{
        "key": row["id"],
        "op": "explain.alerts",
        "args": {
            "symbol": "RESERVES" if row["scenario"] == "business" else "PORTFOLIO",
            "close": row["close"],
            "index": row["index"],
            "signal": FAST_SIGNAL,
            "lookback_inputs": 3,
        },
    } for row in loaded]
    found = client.map_calls(jobs, workers)
    for row in loaded:
        alerts = found[row["id"]]["result"]["alerts"]
        from riaguard_sims.study import _compact_alerts
        row["fast_alerts"] = _compact_alerts(alerts, row["index"])


def prepare_selection(client: EngineClient, workers: int = 8, paths: int | None = None) -> tuple[dict, dict]:
    protocol = load_protocol()
    reference = load_rule()
    seeded = selection_rule(reference, protocol)
    if paths is not None:
        seeded["random_paths"]["count"] = paths
    prepared: dict[str, list[dict]] = {}
    for scenario in ("business", "retiree"):
        specs = random_specs(seeded, scenario, seeded["random_paths"]["count"])
        for spec in specs:
            spec["scenario"] = scenario
        print(f"loading {scenario} selection markets ({len(specs)} paths)", flush=True)
        loaded = load_market(client, specs, workers)
        print(f"loading {scenario} selection alerts", flush=True)
        alert_jobs = [{
            "key": row["id"],
            "op": "explain.alerts",
            "args": {
                "symbol": "RESERVES" if scenario == "business" else "PORTFOLIO",
                "close": row["close"],
                "index": row["index"],
                "signal": {"name": "ema_cross", "params": [20, 80]},
                "lookback_inputs": 3,
            },
        } for row in loaded]
        alerts = client.map_calls(alert_jobs, workers)
        rows = []
        for row in loaded:
            compact = _compact_alerts(alerts[row["id"]]["result"]["alerts"], row["index"])
            risky = simple_returns(row["close"])
            base_w = constant_weights(len(risky), seeded, scenario)
            baseline = run_arm(risky, base_w, seeded, scenario, charge_costs=False)
            base_dd = local_drawdown(baseline["returns"])
            rows.append({
                **row,
                "alerts": compact,
                "risky": risky,
                "baseline_ending": baseline["ending"],
                "baseline_maxdd": min(base_dd) if base_dd else 0.0,
                "fast_alerts": [],
            })
        _fetch_fast(client, rows, workers)
        prepared[scenario] = rows
        print(f"prepared {scenario} selection paths {len(rows)}", flush=True)
    return protocol, prepared


def score_grid(prepared: dict, rule: dict) -> list[dict]:
    ranked = []
    for order, point in enumerate(rule["grid"]):
        medians = {}
        dd_medians = {}
        for scenario, rows in prepared.items():
            gaps = []
            dd_gaps = []
            for row in rows:
                weights = weights_for_point(
                    rule, point, len(row["risky"]), row["alerts"], row["index"],
                    row["risky"], row["fast_alerts"], scenario,
                )
                arm = run_arm(row["risky"], weights, rule, scenario, charge_costs=True)
                gaps.append(arm["ending"] - row["baseline_ending"])
                dd_gaps.append(min(local_drawdown(arm["returns"])) - row["baseline_maxdd"])
            medians[scenario] = percentile(gaps, 0.5)
            dd_medians[scenario] = percentile(dd_gaps, 0.5)
        score = (medians["business"] + medians["retiree"]) / 2.0
        dd_score = (dd_medians["business"] + dd_medians["retiree"]) / 2.0
        ranked.append({
            "rule": rule["id"],
            "point": point["id"],
            "order": order,
            "score": score,
            "dd_score": dd_score,
            "median_gap": medians,
            "median_maxdd_gap": dd_medians,
        })
        print(f"  {rule['id']} {point['id']} score={score:.2f} dd={dd_score:.6f}", flush=True)
    # Earlier grid point wins a remaining tie. That order is the file order.
    ranked.sort(key=lambda row: (-row["score"], -row["dd_score"], row["order"]))
    return ranked
