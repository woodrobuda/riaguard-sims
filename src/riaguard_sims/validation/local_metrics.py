# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Local copies of riaguard metric formulas, used only to rank walk-forward folds.

Headline figures still come from the riaguard CLI. These helpers match
`riaguard.metrics` so a fold choice does not start a new CLI process.
"""

from __future__ import annotations

import math


def _clean(returns: list[float]) -> list[float]:
    return [0.0 if value is None else float(value) for value in returns]


def cagr(returns: list[float], periods_per_year: int = 252) -> float:
    values = _clean(returns)
    if not values:
        return float("nan")
    wealth = 1.0
    for value in values:
        wealth *= 1.0 + value
    if wealth <= 0:
        return float("nan")
    return wealth ** (periods_per_year / len(values)) - 1.0


def max_drawdown(returns: list[float]) -> float:
    equity = 1.0
    peak = 1.0
    worst = 0.0
    for value in _clean(returns):
        equity *= 1.0 + value
        peak = max(peak, equity)
        worst = min(worst, equity / peak - 1.0)
    return worst


def calmar(returns: list[float], periods_per_year: int = 252) -> float:
    drawdown = max_drawdown(returns)
    growth = cagr(returns, periods_per_year)
    if drawdown < 0 and math.isfinite(growth):
        return growth / abs(drawdown)
    return float("nan")


def sharpe(returns: list[float], periods_per_year: int = 252) -> float:
    values = _clean(returns)
    if len(values) < 2:
        return float("nan")
    mean = sum(values) / len(values)
    var = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
    if var <= 0:
        return float("nan")
    return mean / math.sqrt(var) * math.sqrt(periods_per_year)
