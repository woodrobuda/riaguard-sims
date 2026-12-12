# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Run the pre-registered rule on historical stand-ins and random paths.

Prices and alerts come from the riaguard CLI. Dollar balances are bookkeeping
in this driver. Worst drop is riaguard's metrics.max_drawdown.
"""

from __future__ import annotations

import math
from typing import Any

from riaguard_sims.client import EngineClient
from riaguard_sims.portfolio import simple_returns
from riaguard_sims.rule import (
    alert_bar,
    constant_weights,
    label_pair,
    load_rule,
    run_arm,
    target_weights,
)
from riaguard_sims.stress import all_stress_paths

SIGNAL = {"name": "ema_cross", "params": [20, 80]}


def trailing_vol(returns: list[float], window: int, periods: int) -> list[float | None]:
    out: list[float | None] = []
    for i in range(len(returns)):
        if i + 1 < window:
            out.append(None)
            continue
        chunk = returns[i + 1 - window: i + 1]
        mean = sum(chunk) / window
        var = sum((x - mean) ** 2 for x in chunk) / (window - 1)
        out.append(math.sqrt(var) * math.sqrt(periods))
    return out


def inflation_index(n: int, annual: float, periods: int) -> list[float]:
    step = 1.0 + annual / periods
    return [step ** i for i in range(n)]


def local_drawdown(returns: list[float]) -> list[float]:
    """Same recurrence as riaguard.metrics.drawdown, for the middle-bar index."""
    level = 1.0
    equity = []
    for ret in returns:
        level *= 1.0 + ret
        equity.append(level)
    series = [1.0, *equity]
    peak = series[0]
    out = []
    for i, value in enumerate(series):
        peak = max(peak, value)
        if i == 0:
            continue
        out.append(value / peak - 1.0)
    return out


def random_specs(rule: dict, scenario: str, count: int | None = None) -> list[dict]:
    block = rule["random_paths"]
    n_paths = block["count"] if count is None else count
    specs = []
    for i in range(n_paths):
        if scenario == "business":
            params = dict(rule["business"]["risky"])
            regime = "single"
            input_params = dict(rule["business"]["input_cost"])
            input_seed = block["seed"] + i + int(input_params.pop("seed_offset"))
        else:
            params = dict(rule["retiree"]["even_paths"] if i % 2 == 0 else rule["retiree"]["odd_paths"])
            regime = "calm" if i % 2 == 0 else "stress"
            input_params = None
            input_seed = None
        specs.append({
            "id": f"r{i:04d}",
            "kind": "random",
            "name": f"random {i}",
            "scenario": scenario,
            "regime": regime,
            "seed": block["seed"] + i,
            "n": block["n_bars"],
            "start": block["start"],
            "params": params,
            "input_params": input_params,
            "input_seed": input_seed,
        })
    return specs


def historical_specs(rule: dict, scenario: str) -> list[dict]:
    specs = []
    for path in all_stress_paths():
        input_params = None
        input_seed = None
        if scenario == "business":
            input_params = dict(rule["business"]["input_cost"])
            input_seed = int(path["seed"]) + int(input_params.pop("seed_offset"))
        specs.append({
            "id": path["id"],
            "kind": "historical",
            "name": path["name"],
            "scenario": scenario,
            "regime": "stress",
            "seed": path["seed"],
            "n": len(path["close"]),
            "start": path["index"][0][:10],
            "params": None,
            "close": path["close"],
            "index": path["index"],
            "input_params": input_params,
            "input_seed": input_seed,
            "stress_start": path["index"][path["peak_bar"]],
            "stress_end": path["index"][path["trough_bar"]],
            "data_note": {
                "target_drawdown": path["target_drawdown"],
                "realized_peak_to_trough": path["realized_peak_to_trough"],
                "realized_decline_vol": path["realized_decline_vol"],
                "noise_sigma": path["noise_sigma"],
                "peak": path["peak"],
                "trough": path["trough"],
            },
        })
    return specs


def _price_args(spec: dict, params: dict, seed: int) -> dict:
    return {
        "n": spec["n"],
        "seed": seed,
        "mu": params["mu"],
        "sigma": params["sigma"],
        "cycle_period": params["cycle_period"],
        "cycle_amp": params["cycle_amp"],
        "start": spec["start"],
    }


def load_market(client: EngineClient, specs: list[dict], workers: int) -> list[dict]:
    from riaguard_sims.userdata import load_price_csv

    jobs = []
    for spec in specs:
        if spec.get("close") is None and not spec.get("price_csv"):
            jobs.append({
                "key": (spec["id"], "risky"),
                "op": "data.synthetic_prices",
                "args": _price_args(spec, spec["params"], spec["seed"]),
            })
        if spec.get("input_csv"):
            continue
        if spec.get("input_params") is not None:
            jobs.append({
                "key": (spec["id"], "input"),
                "op": "data.synthetic_prices",
                "args": _price_args(spec, spec["input_params"], spec["input_seed"]),
            })
    fetched = client.map_calls(jobs, workers) if jobs else {}
    loaded = []
    for spec in specs:
        row = dict(spec)
        if row.get("price_csv"):
            frame = load_price_csv(row["price_csv"])
            row["close"] = frame["close"]
            row["index"] = frame["index"]
            row["series_label"] = "user file"
        elif row.get("close") is None:
            frame = fetched[(row["id"], "risky")]["result"]
            row["close"] = frame["close"]
            row["index"] = frame["index"]
        if row.get("input_csv"):
            frame = load_price_csv(row["input_csv"])
            row["input_close"] = _align_input(frame["close"], len(row["close"]))
        elif row.get("input_params") is not None:
            frame = fetched[(row["id"], "input")]["result"]
            row["input_close"] = _align_input(frame["close"], len(row["close"]))
        else:
            row["input_close"] = None
        loaded.append(row)
    return loaded


def _align_input(closes: list[float], n: int) -> list[float]:
    if len(closes) == n:
        return closes
    if len(closes) > n:
        return closes[:n]
    if not closes:
        return [100.0] * n
    return closes + [closes[-1]] * (n - len(closes))


def _compact_alerts(alerts: list[dict], index: list[str]) -> list[dict]:
    out = []
    for alert in alerts:
        features = alert.get("features") or {}
        out.append({
            "bar": alert_bar(alert, index),
            "ts": alert["ts"],
            "crossed": alert["crossed"],
            "from": alert["from"],
            "to": alert["to"],
            "score": alert["score"],
            "threshold": alert["threshold"],
            "event": alert.get("event"),
            "features": {key: features[key] for key in sorted(features)},
            "disclaimer": alert.get("disclaimer"),
        })
    return out


def evaluate(client: EngineClient, rule: dict, scenario: str, loaded: list[dict], workers: int) -> list[dict]:
    alert_jobs = []
    for row in loaded:
        alert_jobs.append({
            "key": row["id"],
            "op": "explain.alerts",
            "args": {
                "symbol": "RESERVES" if scenario == "business" else "PORTFOLIO",
                "close": row["close"],
                "index": row["index"],
                "signal": SIGNAL,
                "lookback_inputs": 5,
            },
        })
    alert_responses = client.map_calls(alert_jobs, workers)
    prepared = []
    dd_jobs = []
    for row in loaded:
        alerts = _compact_alerts(alert_responses[row["id"]]["result"]["alerts"], row["index"])
        risky = simple_returns(row["close"])
        base_w = constant_weights(len(risky), rule, scenario)
        rule_w = target_weights(len(risky), alerts, row["index"], rule, scenario)
        baseline = run_arm(risky, base_w, rule, scenario, charge_costs=False)
        ruled = run_arm(risky, rule_w, rule, scenario, charge_costs=True)
        dd_jobs.append({"key": (row["id"], "base"), "op": "metrics.max_drawdown", "args": {"returns": baseline["returns"]}})
        dd_jobs.append({"key": (row["id"], "rule"), "op": "metrics.max_drawdown", "args": {"returns": ruled["returns"]}})
        prepared.append((row, alerts, risky, baseline, ruled))
    drawdowns = client.map_calls(dd_jobs, workers)
    records = []
    for row, alerts, risky, baseline, ruled in prepared:
        maxdd_base = float(drawdowns[(row["id"], "base")]["result"]["value"])
        maxdd_rule = float(drawdowns[(row["id"], "rule")]["result"]["value"])
        labels = label_pair(baseline, ruled, maxdd_base, maxdd_rule)
        base_dd = local_drawdown(baseline["returns"])
        rule_dd = local_drawdown(ruled["returns"])
        middle = min(range(len(base_dd)), key=lambda i: base_dd[i])
        vol = trailing_vol(risky, int(rule["vol_window"]), int(rule["periods_per_year"]))
        infl = inflation_index(len(risky), float(rule["inflation_annual"]), int(rule["periods_per_year"]))
        summary = {
            "id": row["id"],
            "kind": row["kind"],
            "name": row["name"],
            "scenario": scenario,
            "regime": row["regime"],
            "seed": row["seed"],
            "n": len(risky),
            "start": row["index"][0],
            "end": row["index"][-1],
            "middle_bar": middle,
            "middle_date": row["index"][middle],
            "alert_count": len(alerts),
            "down_alerts": sum(1 for item in alerts if item["crossed"] == "down"),
            "up_alerts": sum(1 for item in alerts if item["crossed"] == "up"),
            **labels,
            "runway_start_base": baseline["runway"][0],
            "runway_start_rule": ruled["runway"][0],
            "runway_middle_base": baseline["runway"][middle],
            "runway_middle_rule": ruled["runway"][middle],
            "wealth_start_base": baseline["wealth"][0],
            "wealth_start_rule": ruled["wealth"][0],
            "wealth_middle_base": baseline["wealth"][middle],
            "wealth_middle_rule": ruled["wealth"][middle],
            "maxdd_to_middle_base": min(base_dd[: middle + 1]),
            "maxdd_to_middle_rule": min(rule_dd[: middle + 1]),
        }
        if row["kind"] == "historical":
            summary["data_note"] = row["data_note"]
            summary["stress_start"] = row["stress_start"]
            summary["stress_end"] = row["stress_end"]
        timeline = {
            "id": row["id"],
            "index": row["index"],
            "wealth_base": baseline["wealth"],
            "wealth_rule": ruled["wealth"],
            "drawdown_base": base_dd,
            "drawdown_rule": rule_dd,
            "runway_base": baseline["runway"],
            "runway_rule": ruled["runway"],
            "weight_base": baseline["weights"],
            "weight_rule": ruled["weights"],
            "volatility": vol,
            "withdrawal": baseline["withdrawal"],
            "inflation": infl,
            "input_cost": row["input_close"],
            "alerts": alerts,
            "stress_start": row.get("stress_start"),
            "stress_end": row.get("stress_end"),
            "regime": row["regime"],
            "middle_bar": middle,
        }
        records.append({"summary": summary, "timeline": timeline})
    return records


def select_timelines(records: list[dict], extra_cap: int) -> dict[str, dict]:
    """Keep every hurt and ruin path, the extremes, the historical windows, and a few successes."""
    chosen: dict[str, dict] = {}

    def keep(record: dict) -> None:
        chosen[record["summary"]["id"]] = record["timeline"]

    for record in records:
        summary = record["summary"]
        if summary["hurt"] or summary["ruin_base"] or summary["ruin_rule"] or summary["kind"] == "historical":
            keep(record)
    if records:
        keep(min(records, key=lambda rec: rec["summary"]["ending_base"]))
        keep(max(records, key=lambda rec: rec["summary"]["ending_base"]))
        keep(min(records, key=lambda rec: rec["summary"]["ending_rule"]))
        keep(max(records, key=lambda rec: rec["summary"]["ending_rule"]))
        keep(min(records, key=lambda rec: rec["summary"]["maxdd_base"]))
        keep(min(records, key=lambda rec: rec["summary"]["maxdd_rule"]))
        helped = [rec for rec in records if rec["summary"]["helped"]]
        helped.sort(key=lambda rec: rec["summary"]["ending_gap"], reverse=True)
        for record in helped[:extra_cap]:
            keep(record)
    return chosen


def percentile(values: list[float], p: float) -> float:
    if not values:
        raise ValueError("empty sample")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * p
    lo = int(pos)
    hi = min(lo + 1, len(ordered) - 1)
    frac = pos - lo
    return ordered[lo] * (1.0 - frac) + ordered[hi] * frac


def group_stats(summaries: list[dict]) -> dict[str, Any]:
    n = len(summaries)
    if n == 0:
        return {"n": 0}
    gaps = [row["ending_gap"] for row in summaries]
    dd_gaps = [row["maxdd_gap"] for row in summaries]
    helped = sum(1 for row in summaries if row["helped"])
    hurt = sum(1 for row in summaries if row["hurt"])
    ties = sum(1 for row in summaries if row["tie"])
    milder = sum(1 for row in summaries if row["milder_drawdown"])
    worse_dd = sum(1 for row in summaries if row["worse_drawdown"])
    ruin_base = sum(1 for row in summaries if row["ruin_base"])
    ruin_rule = sum(1 for row in summaries if row["ruin_rule"])
    both_hurt_and_milder = sum(1 for row in summaries if row["hurt"] and row["milder_drawdown"])
    return {
        "n": n,
        "helped": helped,
        "hurt": hurt,
        "tie": ties,
        "helped_rate": helped / n,
        "hurt_rate": hurt / n,
        "tie_rate": ties / n,
        "milder_drawdown": milder,
        "milder_drawdown_rate": milder / n,
        "worse_drawdown": worse_dd,
        "worse_drawdown_rate": worse_dd / n,
        "hurt_and_milder_drawdown": both_hurt_and_milder,
        "ruin_base": ruin_base,
        "ruin_rule": ruin_rule,
        "ruin_base_rate": ruin_base / n,
        "ruin_rule_rate": ruin_rule / n,
        "ending_gap": _spread(gaps),
        "maxdd_gap": _spread(dd_gaps),
        "ending_base": _spread([row["ending_base"] for row in summaries]),
        "ending_rule": _spread([row["ending_rule"] for row in summaries]),
        "maxdd_base": _spread([row["maxdd_base"] for row in summaries]),
        "maxdd_rule": _spread([row["maxdd_rule"] for row in summaries]),
    }


def _spread(values: list[float]) -> dict[str, float]:
    return {
        "p10": percentile(values, 0.10),
        "median": percentile(values, 0.50),
        "p90": percentile(values, 0.90),
    }


def run_study(
    client: EngineClient,
    scenario: str,
    *,
    paths: int | None = None,
    workers: int = 4,
    rule: dict | None = None,
) -> dict:
    rule = rule or load_rule()
    specs = historical_specs(rule, scenario) + random_specs(rule, scenario, paths)
    loaded = load_market(client, specs, workers)
    records = evaluate(client, rule, scenario, loaded, workers)
    extra = int(rule["explorer"]["full_timeline_extra_cap"])
    timelines = select_timelines(records, extra)
    summaries = [rec["summary"] for rec in records]
    random_rows = [row for row in summaries if row["kind"] == "random"]
    historical_rows = [row for row in summaries if row["kind"] == "historical"]
    return {
        "scenario": scenario,
        "engine": client.name,
        "rule_id": rule["id"],
        "seed": rule["random_paths"]["seed"],
        "path_count_random": len(random_rows),
        "summaries": summaries,
        "timelines": timelines,
        "stats_random": group_stats(random_rows),
        "stats_historical": group_stats(historical_rows),
        "stored_timeline_ids": sorted(timelines),
    }
