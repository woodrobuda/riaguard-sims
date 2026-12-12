# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Withdrawal and stitch bookkeeping, with no CLI."""

from riaguard_sims.portfolio import (
    apply_withdrawal,
    portfolio_returns,
    position_changes,
    reverse_returns,
    scale_to_notional,
    simple_returns,
    stitch_regimes,
)


def test_simple_returns_lead_with_zero():
    got = simple_returns([100.0, 110.0, 99.0])
    assert got[0] == 0.0
    assert abs(got[1] - 0.1) < 1e-12
    assert abs(got[2] - (-0.1)) < 1e-12


def test_scale_and_blend():
    dollars = scale_to_notional([50.0, 100.0], 200.0)
    assert dollars == [200.0, 400.0]
    blended = portfolio_returns([dollars, [100.0, 100.0]])
    assert blended[0] == 0.0
    assert abs(blended[1] - (500.0 / 300.0 - 1.0)) < 1e-12


def test_withdrawal_stops_at_zero():
    book = apply_withdrawal([0.0, 0.10, -0.50], 100.0, 10.0)
    assert abs(book["wealth"][1] - 100.0) < 1e-9
    assert abs(book["wealth"][2] - 40.0) < 1e-12
    assert book["ruin_bar"] is None
    assert abs(book["withdrawn"] - 20.0) < 1e-12
    broke = apply_withdrawal([0.0, -0.9], 50.0, 40.0)
    assert broke["ending_wealth"] == 0.0
    assert broke["ruin_bar"] == 1


def test_reverse_keeps_the_leading_zero():
    assert reverse_returns([0.0, 0.1, -0.2, 0.3]) == [0.0, 0.3, -0.2, 0.1]


def test_stitch_is_continuous_and_keeps_the_stress_return():
    closes, index, returns = stitch_regimes([10.0, 12.0], ["a", "b"], [4.0, 5.0, 3.0], ["c", "d", "e"])
    assert closes == [10.0, 12.0, 15.0, 9.0]
    assert index == ["a", "b", "d", "e"]
    assert abs(returns[2] - (5.0 / 4.0 - 1.0)) < 1e-12
    assert abs(returns[3] - (3.0 / 5.0 - 1.0)) < 1e-12


def test_position_changes_open_from_zero():
    assert position_changes([0.0, 1.0, 1.0, 0.0]) == [0.0, 1.0, 0.0, -1.0]
