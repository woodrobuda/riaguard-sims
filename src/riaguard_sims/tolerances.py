# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Numeric tolerances from riaguard docs/PARITY.md.

Strings, booleans, integers, and config hashes are exact. Floats use the
absolute and relative tolerances documented for that op.
"""

from __future__ import annotations

# (atol, rtol). Relative tolerance is applied to the larger absolute value.
_DEFAULT = (1e-6, 1e-6)

TOLERANCES: dict[str, tuple[float, float]] = {
    "streaming.ema": (1e-8, 1e-9),
    "streaming.sma": (1e-8, 1e-9),
    "streaming.wma": (1e-8, 1e-9),
    "streaming.fir": (1e-8, 1e-9),
    "streaming.iir": (1e-8, 1e-9),
    "streaming.kalman_trend": (1e-6, 1e-6),
    "streaming.kalman_hedge": (1e-6, 1e-6),
    "streaming.rolling_zscore": (1e-8, 1e-9),
    "spectral.butter_lowpass": (1e-8, 1e-9),
    "spectral.periodogram": (1e-6, 1e-6),
    "spectral.welch": (1e-6, 1e-6),
    "spectral.dominant_period": (1e-6, 1e-6),
    "spectral.group_delay": (1e-6, 1e-6),
    "spectral.hilbert_phase": (1e-6, 1e-6),
    "spectral.wavelet_denoise": (1e-6, 1e-6),
    "spectral.wavelet_mra": (1e-6, 1e-6),
    "spectral.zero_phase": (1e-6, 1e-6),
    "spectral.rolling_causal": (1e-6, 1e-6),
    "signals.compute": (1e-8, 1e-9),
    "strategies.compute": (1e-8, 1e-9),
    "backtest.run_signal": (1e-8, 1e-9),
    "backtest.walk_forward": (1e-6, 1e-6),
    "backtest.assert_causal": (1e-8, 1e-9),
    "engine.simulate": (1e-8, 1e-9),
    "engine.run": (1e-8, 1e-9),
    "engine.walk_forward": (1e-6, 1e-6),
    "engine.target_position": (1e-8, 1e-9),
    "engine.sizing_scale": (1e-8, 1e-9),
    "engine.assert_causal": (1e-8, 1e-9),
    "explain.alerts": (1e-8, 1e-9),
    "explain.config_hash": (1e-12, 0.0),
    "costs.apply": (1e-8, 1e-9),
    "metrics.sharpe": (1e-8, 1e-9),
    "metrics.sortino": (1e-8, 1e-9),
    "metrics.cagr": (1e-8, 1e-9),
    "metrics.max_drawdown": (1e-8, 1e-9),
    "metrics.max_drawdown_duration": (1e-12, 0.0),
    "metrics.hit_rate": (1e-8, 1e-9),
    "metrics.turnover": (1e-8, 1e-9),
    "metrics.exposure": (1e-8, 1e-9),
    "metrics.summary": (1e-8, 1e-9),
    "metrics.drawdown": (1e-8, 1e-9),
    "metrics.equity_curve": (1e-8, 1e-9),
    "metrics.expected_max_sharpe": (1e-8, 1e-8),
    "metrics.pbo": (1e-6, 1e-6),
    "metrics.calmar": (1e-8, 1e-9),
    "metrics.psr": (1e-8, 1e-9),
    "metrics.dsr": (1e-8, 1e-9),
    "splits.walk_forward": (1e-6, 1e-6),
    "splits.purged_kfold": (1e-8, 1e-9),
    "quality.check_bars": (1e-8, 1e-9),
    "quality.clean_bars": (1e-8, 1e-9),
    "quality.expected_sessions": (1e-8, 1e-9),
    "quality.bad_ticks": (1e-8, 1e-9),
    "quality.adjust_for_splits": (1e-8, 1e-9),
    "quality.regular_session": (1e-8, 1e-9),
    "bars.tick": (1e-8, 1e-9),
    "bars.volume": (1e-8, 1e-9),
    "bars.time": (1e-8, 1e-9),
    "bars.dollar": (1e-8, 1e-9),
    "data.synthetic_prices": (1e-8, 1e-9),
    "data.synthetic_ticks": (1e-8, 1e-9),
    "data.fetch": (1e-8, 1e-9),
    "data.load_csv": (1e-8, 1e-9),
    "plugins.list": (1e-12, 0.0),
    "ai.status": (1e-8, 1e-9),
    "ai.explain_alert": (1e-8, 1e-9),
}


def tolerance_for(op: str) -> tuple[float, float]:
    if op in TOLERANCES:
        return TOLERANCES[op]
    if op.startswith("metrics."):
        return (1e-8, 1e-9)
    return _DEFAULT
