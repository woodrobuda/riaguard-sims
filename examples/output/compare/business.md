# Compare business: Python reference vs Rust

Not financial advice. This report only checks whether the two CLIs agree. It does not place orders.

Pinned riaguard commit: `e0bf58eeb3cf6dda26407eb0ea721ce2137772c6`.

riaguard docs/PARITY.md; the engine field is ignored at every level.

Steps matched: 25. Steps that differed: 0.

- `offline` `data.fetch`: match (atol 1e-08, rtol 1e-09)
- `cash_prices` `data.synthetic_prices`: match (atol 1e-08, rtol 1e-09)
- `reserves_prices` `data.synthetic_prices`: match (atol 1e-08, rtol 1e-09)
- `inputs_prices` `data.synthetic_prices`: match (atol 1e-08, rtol 1e-09)
- `reserves_quality` `quality.check_bars`: match (atol 1e-08, rtol 1e-09)
- `cash_quality` `quality.check_bars`: match (atol 1e-08, rtol 1e-09)
- `inputs_quality` `quality.check_bars`: match (atol 1e-08, rtol 1e-09)
- `cash_summary` `metrics.summary`: match (atol 1e-08, rtol 1e-09)
- `reserve_summary` `metrics.summary`: match (atol 1e-08, rtol 1e-09)
- `blend_summary` `metrics.summary`: match (atol 1e-08, rtol 1e-09)
- `reserve_drawdown` `metrics.drawdown`: match (atol 1e-08, rtol 1e-09)
- `blend_equity` `metrics.equity_curve`: match (atol 1e-08, rtol 1e-09)
- `hedge` `streaming.kalman_hedge`: match (atol 1e-06, rtol 1e-06)
- `reserve_trend` `streaming.kalman_trend`: match (atol 1e-06, rtol 1e-06)
- `reserve_zscore` `streaming.rolling_zscore`: match (atol 1e-08, rtol 1e-09)
- `overlay_signal` `signals.compute`: match (atol 1e-08, rtol 1e-09)
- `alerts` `explain.alerts`: match (atol 1e-08, rtol 1e-09)
- `config_hash` `explain.config_hash`: match (atol 1e-12, rtol 0.0)
- `overlay_backtest` `engine.run`: match (atol 1e-08, rtol 1e-09)
- `hold_backtest` `engine.run`: match (atol 1e-08, rtol 1e-09)
- `overlay_costs` `costs.apply`: match (atol 1e-08, rtol 1e-09)
- `input_period` `spectral.dominant_period`: match (atol 1e-06, rtol 1e-06)
- `input_filter_design` `spectral.butter_lowpass`: match (atol 1e-08, rtol 1e-09)
- `input_filter` `streaming.iir`: match (atol 1e-08, rtol 1e-09)
- `ai_status` `ai.status`: match (atol 1e-08, rtol 1e-09)

No differences outside the documented tolerances.
