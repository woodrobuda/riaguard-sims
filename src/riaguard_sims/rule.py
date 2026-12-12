# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""The pre-registered response rule. Parameters are read from config and not fitted."""

from __future__ import annotations

import json
from pathlib import Path

RULE_COMMIT = "19d9d37b3c44bff0382aed079de221f173ea207a"
RULE_PATH = Path(__file__).resolve().parents[2] / "config" / "response_rule.json"


def load_rule(path: Path | None = None) -> dict:
    raw = (path or RULE_PATH).read_text(encoding="utf-8")
    rule = json.loads(raw)
    if rule.get("id") != "fixed_share_on_direction":
        raise ValueError(f"unexpected rule id {rule.get('id')!r}")
    return rule


def per_side_fraction(rule: dict) -> float:
    costs = rule["costs"]
    bps = costs["commission_bps"] + costs["half_spread_bps"] + costs["slippage_bps"]
    return bps / 10000.0


def cash_bar_return(rule: dict) -> float:
    return rule["cash_annual_rate"] / rule["periods_per_year"]


def withdrawal_per_bar(rule: dict, scenario: str) -> float:
    if scenario == "business":
        return 0.0
    annual = rule["retiree"]["annual_withdrawal"]
    return annual / rule["periods_per_year"]


def starting_state(rule: dict, scenario: str) -> tuple[float, float]:
    block = rule[scenario]
    return float(block["starting_wealth"]), float(block["starting_risky_weight"])


def alert_bar(alert: dict, index: list[str]) -> int:
    ts = str(alert["ts"])
    if ts in index:
        return index.index(ts)
    day = ts[:10]
    for i, label in enumerate(index):
        if str(label)[:10] == day:
            return i
    raise KeyError(f"alert timestamp {ts} is not on the path index")


def target_weights(n: int, alerts: list[dict], index: list[str], rule: dict, scenario: str) -> list[float]:
    """Risky weight that earns each bar. Changes start `delay_bars` after an alert."""
    _, start_w = starting_state(rule, scenario)
    reduced = start_w * (1.0 - rule["shift_share"])
    delay = int(rule["delay_bars"])
    weights = [start_w] * n
    ordered = sorted(alerts, key=lambda row: alert_bar(row, index))
    for alert in ordered:
        crossed = alert.get("crossed")
        if crossed == "down":
            new_w = reduced
        elif crossed == "up":
            new_w = start_w
        else:
            continue
        start = alert_bar(alert, index) + delay
        if start >= n:
            continue
        for i in range(start, n):
            weights[i] = new_w
    return weights


def run_arm(
    risky_returns: list[float],
    weights: list[float],
    rule: dict,
    scenario: str,
    *,
    charge_costs: bool,
) -> dict:
    """Apply one mix path. Dollars are bookkeeping. riaguard scores the returns later."""
    wealth0, _ = starting_state(rule, scenario)
    cash_r = cash_bar_return(rule)
    withdraw = withdrawal_per_bar(rule, scenario)
    cost_fraction = per_side_fraction(rule) if charge_costs else 0.0
    monthly = _monthly_need(rule, scenario)
    wealth = wealth0
    path = []
    rets = []
    runway = []
    taken = []
    ruin_bar = None
    prev_w = weights[0]
    for i, risky_r in enumerate(risky_returns):
        w = weights[i]
        trade = abs(w - prev_w) if i else 0.0
        gross = w * risky_r + (1.0 - w) * cash_r
        net = gross - trade * cost_fraction
        wealth = wealth * (1.0 + net)
        pay = min(withdraw, wealth) if wealth > 0 else 0.0
        wealth -= pay
        if wealth <= 1e-8:
            wealth = 0.0
            if ruin_bar is None and (pay > 0 or net < 0):
                ruin_bar = i
        path.append(wealth)
        if i == 0:
            rets.append(wealth / wealth0 - 1.0 if wealth0 else 0.0)
        else:
            prev = path[-2]
            rets.append(wealth / prev - 1.0 if prev > 0 else 0.0)
        cash_dollars = wealth * (1.0 - w)
        runway.append(cash_dollars / monthly if monthly else 0.0)
        taken.append(pay)
        prev_w = w
    return {
        "wealth": path,
        "returns": rets,
        "runway": runway,
        "withdrawal": taken,
        "weights": list(weights),
        "ending": path[-1] if path else wealth0,
        "ruin_bar": ruin_bar,
        "ruined": ruin_bar is not None or (path and path[-1] <= 0.0),
    }


def _monthly_need(rule: dict, scenario: str) -> float:
    if scenario == "business":
        return float(rule["business"]["monthly_outflow"])
    return float(rule["retiree"]["annual_withdrawal"]) / 12.0


def constant_weights(n: int, rule: dict, scenario: str) -> list[float]:
    _, start_w = starting_state(rule, scenario)
    return [start_w] * n


def label_pair(baseline: dict, rule_arm: dict, maxdd_base: float, maxdd_rule: float) -> dict:
    end_b = baseline["ending"]
    end_r = rule_arm["ending"]
    helped = end_r > end_b
    hurt = end_r < end_b
    return {
        "ending_base": end_b,
        "ending_rule": end_r,
        "ending_gap": end_r - end_b,
        "maxdd_base": maxdd_base,
        "maxdd_rule": maxdd_rule,
        "maxdd_gap": maxdd_rule - maxdd_base,
        "helped": helped,
        "hurt": hurt,
        "tie": not helped and not hurt,
        "milder_drawdown": maxdd_rule > maxdd_base,
        "worse_drawdown": maxdd_rule < maxdd_base,
        "ruin_base": bool(baseline["ruined"]),
        "ruin_rule": bool(rule_arm["ruined"]),
        "runway_end_base": baseline["runway"][-1] if baseline["runway"] else 0.0,
        "runway_end_rule": rule_arm["runway"][-1] if rule_arm["runway"] else 0.0,
    }
