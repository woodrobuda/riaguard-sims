# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Volatility is known only from returns that have already happened."""

from riaguard_sims.rules_apply import _vol_at, weights_vol
from riaguard_sims.study import trailing_vol


def _index(n: int) -> list[str]:
    return [f"2020-06-{(i % 28) + 1:02d}T00:00:00+00:00#{i}" for i in range(n)]


def test_vol_waits_for_a_full_window_of_real_returns():
    returns = [0.02, -0.01, 0.03, 0.00, -0.02, 0.04]
    window = 3
    vol = _vol_at(returns, window, 252)
    assert vol[:3] == [None, None, None]
    assert vol[3] == trailing_vol(returns[:3], window, 252)[-1]
    assert vol[5] == trailing_vol(returns[:5], window, 252)[-1]
    # The return earned on the bar itself is not inside that bar's vol.
    assert vol[4] != trailing_vol(returns[:5], window, 252)[-1]


def test_vol_weight_stays_put_until_the_window_is_full():
    n = 8
    index = [f"2020-01-0{i + 1}T00:00:00+00:00" for i in range(n)]
    alerts = [{"ts": index[0], "crossed": "down", "from": 1, "to": -1, "score": -0.2}]
    returns = [0.01, -0.02, 0.03, 0.04, -0.01, 0.02, 0.0, 0.01]
    weights = weights_vol(n, alerts, index, returns, 1.0, 1, 0.05, 4, 252)
    assert weights[:4] == [1.0, 1.0, 1.0, 1.0]
    assert weights[4] < 1.0
