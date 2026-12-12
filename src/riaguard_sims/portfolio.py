# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Dollar bookkeeping for the simulations.

These helpers turn CLI price and return series into the persona's hypothetical
balances. They are not riaguard operations and they do not place orders.
"""

from __future__ import annotations


def simple_returns(closes: list[float]) -> list[float]:
    """Close-to-close simple returns. The first bar is 0 (no earlier close)."""
    out = [0.0]
    for i in range(1, len(closes)):
        prev = closes[i - 1]
        out.append(0.0 if prev == 0 else closes[i] / prev - 1.0)
    return out


def scale_to_notional(closes: list[float], notional: float) -> list[float]:
    """Map an index so the first close equals ``notional`` dollars."""
    base = closes[0]
    if base == 0:
        raise ValueError("cannot scale a series whose first close is 0")
    return [notional * c / base for c in closes]


def portfolio_returns(paths: list[list[float]]) -> list[float]:
    """Simple returns of the sum of dollar paths that share a calendar."""
    n = len(paths[0])
    if any(len(p) != n for p in paths):
        raise ValueError("dollar paths must be the same length")
    total = [sum(p[i] for p in paths) for i in range(n)]
    return simple_returns(total)


def stitch_regimes(
    calm_close: list[float],
    calm_index: list[str],
    stress_close: list[float],
    stress_index: list[str],
) -> tuple[list[float], list[str], list[float]]:
    """Join two synthetic regimes without a price jump at the boundary.

    The stressed closes are scaled so the first stressed close equals the last
    calm close. That first stressed bar is then dropped, so the return on the
    first stressed bar that remains is the stressed series' own first return.
    """
    if not calm_close or not stress_close:
        raise ValueError("both regimes need at least one close")
    scale = calm_close[-1] / stress_close[0]
    scaled = [c * scale for c in stress_close]
    closes = list(calm_close) + scaled[1:]
    index = list(calm_index) + list(stress_index)[1:]
    return closes, index, simple_returns(closes)


def apply_withdrawal(
    returns: list[float],
    start_dollars: float,
    withdrawal_per_bar: float,
) -> dict:
    """Apply a fixed dollar withdrawal after each bar's return.

    The account cannot pay out more than it has. After it reaches zero, later
    bars stay at zero. ``net_returns`` is the withdrawal-adjusted series a
    metric call can analyse. Dollar fields are this driver's bookkeeping.
    """
    if start_dollars <= 0:
        raise ValueError("start_dollars must be positive")
    if withdrawal_per_bar < 0:
        raise ValueError("withdrawal_per_bar must be >= 0")
    wealth = float(start_dollars)
    path = [wealth]
    net = [0.0]
    withdrawn = 0.0
    ruin_bar: int | None = None
    for i, ret in enumerate(returns):
        if i == 0:
            continue
        if wealth <= 0:
            net.append(0.0)
            path.append(0.0)
            continue
        grown = wealth * (1.0 + ret)
        take = min(withdrawal_per_bar, max(grown, 0.0))
        wealth = grown - take
        withdrawn += take
        net.append(wealth / path[-1] - 1.0 if path[-1] > 0 else 0.0)
        if wealth <= 1e-8:
            wealth = 0.0
            if ruin_bar is None:
                ruin_bar = i
        path.append(wealth)
    return {
        "net_returns": net,
        "wealth": path,
        "ending_wealth": path[-1],
        "withdrawn": withdrawn,
        "ruin_bar": ruin_bar,
        "start_dollars": start_dollars,
        "withdrawal_per_bar": withdrawal_per_bar,
    }


def reverse_returns(returns: list[float]) -> list[float]:
    """Same returns, last to first, keeping the leading 0 in front."""
    if not returns:
        return []
    body = list(reversed(returns[1:]))
    return [returns[0], *body]


def position_changes(position: list[float]) -> list[float]:
    """Bar-to-bar position change. The first change is the open from zero."""
    if not position:
        return []
    out = [position[0]]
    for i in range(1, len(position)):
        out.append(position[i] - position[i - 1])
    return out
