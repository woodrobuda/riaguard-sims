# Compare retiree: Python reference vs Rust

Not financial advice. This report only checks whether the two CLIs agree. It does not place orders.

Pinned riaguard commit: `e0bf58eeb3cf6dda26407eb0ea721ce2137772c6`.

riaguard docs/PARITY.md; the engine field is ignored at every level.

Steps matched: 23. Steps that differed: 0.

- `calm_prices` `data.synthetic_prices`: match (atol 1e-08, rtol 1e-09)
- `stress_prices` `data.synthetic_prices`: match (atol 1e-08, rtol 1e-09)
- `calm_quality` `quality.check_bars`: match (atol 1e-08, rtol 1e-09)
- `stress_quality` `quality.check_bars`: match (atol 1e-08, rtol 1e-09)
- `market_summary` `metrics.summary`: match (atol 1e-08, rtol 1e-09)
- `withdrawal_summary` `metrics.summary`: match (atol 1e-08, rtol 1e-09)
- `reversed_summary` `metrics.summary`: match (atol 1e-08, rtol 1e-09)
- `withdrawal_drawdown` `metrics.drawdown`: match (atol 1e-08, rtol 1e-09)
- `reversed_drawdown` `metrics.drawdown`: match (atol 1e-08, rtol 1e-09)
- `trend` `streaming.kalman_trend`: match (atol 1e-06, rtol 1e-06)
- `zscore` `streaming.rolling_zscore`: match (atol 1e-08, rtol 1e-09)
- `alerts` `explain.alerts`: match (atol 1e-08, rtol 1e-09)
- `config_hash` `explain.config_hash`: match (atol 1e-12, rtol 0.0)
- `hold_backtest` `engine.run`: match (atol 1e-08, rtol 1e-09)
- `vol_backtest` `engine.run`: match (atol 1e-08, rtol 1e-09)
- `ema_backtest` `engine.run`: match (atol 1e-08, rtol 1e-09)
- `withdrawal_on_hold` `metrics.summary`: match (atol 1e-08, rtol 1e-09)
- `withdrawal_on_vol` `metrics.summary`: match (atol 1e-08, rtol 1e-09)
- `walk_forward` `engine.walk_forward`: match (atol 1e-06, rtol 1e-06)
- `pbo` `metrics.pbo`: match (atol 1e-06, rtol 1e-06)
- `wavelet` `spectral.wavelet_mra`: match (atol 1e-06, rtol 1e-06)
- `causal` `engine.assert_causal`: match (atol 1e-08, rtol 1e-09)
- `ai_status` `ai.status`: match (atol 1e-08, rtol 1e-09)

No differences outside the documented tolerances.
