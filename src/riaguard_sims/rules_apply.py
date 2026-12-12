# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Apply pre-registered rule grids. The reference file is not modified."""

from __future__ import annotations

import json
from pathlib import Path

from riaguard_sims.rule import alert_bar, per_side_fraction, starting_state
from riaguard_sims.study import trailing_vol

RULES_DIR = Path(__file__).resolve().parents[2] / "config" / "rules"

PRE_REGISTRATION = {
    "gradual_steps": "53a640084e9cfabe5e3698e25eb8784b939f27f9",
    "vol_scaled": "3496cb00ca816baaf75a4e0dd0690e26c72a05c5",
    "timed_reentry": "8925f528787121a804e88e3dc5f5f71d9f918fe4",
    "severity_gate": "2b16c2764699f5b12771d427dbc5921f9b2dda90",
}


def load_named_rule(rule_id: str) -> dict:
    path = RULES_DIR / f"{rule_id}.json"
    rule = json.loads(path.read_text(encoding="utf-8"))
    if rule.get("id") != rule_id:
        raise ValueError(rule_id)
    return rule


def list_alternative_rules() -> list[dict]:
    return [load_named_rule(rule_id) for rule_id in PRE_REGISTRATION]


def _ordered(alerts: list[dict], index: list[str]) -> list[dict]:
    return sorted(alerts, key=lambda row: alert_bar(row, index))


def weights_gradual(n, alerts, index, start_w, delay, step, floor_fraction) -> list[float]:
    floor = start_w * floor_fraction
    step_w = start_w * step
    weights = [start_w] * n
    current = start_w
    for alert in _ordered(alerts, index):
        crossed = alert.get("crossed")
        if crossed == "down":
            current = max(floor, current - step_w)
        elif crossed == "up":
            current = min(start_w, current + step_w)
        else:
            continue
        start = alert_bar(alert, index) + delay
        if start >= n:
            continue
        for i in range(start, n):
            weights[i] = current
    return weights


def _vol_at(returns: list[float], window: int, periods: int) -> list[float | None]:
    """Trailing vol known before bar i earns its return.

    Bar i uses the previous `window` returns only, never a placeholder and
    never the return that bar i itself earns. The window is not full until
    `window` real returns have already been observed.
    """
    prior = trailing_vol(returns, window, periods)
    if not prior:
        return []
    # prior[i - 1] is the vol of returns ending at i - 1. prior[i] would
    # include the return earned on bar i, which is not yet known.
    return [None, *prior[:-1]]


def weights_vol(n, alerts, index, returns, start_w, delay, target_vol, window, periods) -> list[float]:
    vol = _vol_at(returns, window, periods)
    reduced_from = [False] * n
    active = False
    for alert in _ordered(alerts, index):
        crossed = alert.get("crossed")
        if crossed == "down":
            active = True
        elif crossed == "up":
            active = False
        else:
            continue
        start = alert_bar(alert, index) + delay
        if start >= n:
            continue
        for i in range(start, n):
            reduced_from[i] = active
    weights = []
    for i in range(n):
        if not reduced_from[i] or vol[i] is None or vol[i] <= 0:
            weights.append(start_w)
        else:
            weights.append(start_w * min(1.0, target_vol / vol[i]))
    return weights


def weights_reentry(n, alerts, index, fast_alerts, start_w, delay, shift_share, point) -> list[float]:
    reduced = start_w * (1.0 - shift_share)
    effects: list[list[tuple]] = [[] for _ in range(n)]
    for alert in _ordered(alerts, index):
        start = alert_bar(alert, index) + delay
        if start < n and alert.get("crossed") in ("down", "up"):
            effects[start].append(("primary", alert["crossed"]))
    if point.get("mode") == "faster_signal":
        for alert in _ordered(fast_alerts or [], index):
            if alert.get("crossed") != "up":
                continue
            start = alert_bar(alert, index) + delay
            if start < n:
                effects[start].append(("fast_up",))
    limit = point.get("max_bars_in_reduced")
    current = start_w
    served = 0
    weights = []
    for i in range(n):
        for kind, *rest in effects[i]:
            if kind == "primary" and rest[0] == "down":
                current = reduced
                served = 0
            elif kind == "primary" and rest[0] == "up":
                current = start_w
                served = 0
            elif kind == "fast_up":
                current = start_w
                served = 0
        if point.get("mode") == "time_limit" and current < start_w - 1e-12:
            if served >= limit:
                current = start_w
                served = 0
            else:
                served += 1
        weights.append(current)
    return weights


def weights_severity(n, alerts, index, start_w, delay, shift_share, threshold) -> list[float]:
    reduced = start_w * (1.0 - shift_share)
    weights = [start_w] * n
    current = start_w
    for alert in _ordered(alerts, index):
        score = alert.get("score")
        crossed = alert.get("crossed")
        if score is None:
            continue
        if crossed == "down" and score <= -threshold:
            current = reduced
        elif crossed == "up" and score >= threshold:
            current = start_w
        else:
            continue
        start = alert_bar(alert, index) + delay
        if start >= n:
            continue
        for i in range(start, n):
            weights[i] = current
    return weights


def weights_for_point(point_rule: dict, point: dict, n: int, alerts, index, returns, fast_alerts, scenario: str) -> list[float]:
    _, start_w = starting_state(point_rule, scenario)
    delay = int(point_rule["delay_bars"])
    kind = point_rule["kind"]
    if kind == "gradual_steps":
        return weights_gradual(n, alerts, index, start_w, delay, point["step"], point["floor_fraction"])
    if kind == "vol_scaled":
        return weights_vol(
            n, alerts, index, returns, start_w, delay,
            point["target_vol"], int(point["vol_window"]), int(point_rule["periods_per_year"]),
        )
    if kind == "timed_reentry":
        return weights_reentry(
            n, alerts, index, fast_alerts, start_w, delay, point_rule["shift_share"], point,
        )
    if kind == "severity_gate":
        return weights_severity(n, alerts, index, start_w, delay, point_rule["shift_share"], point["score_threshold"])
    raise KeyError(kind)


def count_moves(weights: list[float]) -> tuple[int, float]:
    moves = 0
    turnover = 0.0
    for i in range(1, len(weights)):
        change = abs(weights[i] - weights[i - 1])
        if change > 1e-12:
            moves += 1
            turnover += change
    return moves, turnover
