# Copyright 2026 Roy Woods

# Retiree simulation workflow

Jordan Hale is a fictional retiree, not a real person. The starting balance ($800,000) and the withdrawal ($36,000 a year) are scenario assumptions, not an account. Prices are synthetic. The withdrawal itself is bookkeeping in this driver: riaguard never sees a broker, and the metric calls analyse the return series the driver built.

Spec: `src/riaguard_sims/specs/retiree.json`.

## What the scenario is looking at

- A calm regime: seed 101, positive drift, modest volatility, 504 bars from 2019-01-02.
- A stressed regime: seed 202, negative drift, wider volatility, 504 bars. The driver sets the start date to the day after the calm series ends, then scales the stressed closes so the stitch does not jump.
- The same stitched returns played forwards and backwards, with the same dollar withdrawal taken after each bar. That is the sequence-risk comparison.
- A buy-and-hold, a volatility-targeted holding (10% target, leverage capped at 1), and a long-flat EMA overlay, all hypothetical.
- A walk-forward among three EMA settings, and a probability-of-overfitting figure on the three full-sample rules.

The planning note says a drawdown of -20% is where Jordan wanted to revisit the payout.

## Steps

The command is `riaguard-sims run retiree`.

1. `data.synthetic_prices` for the calm regime, then for the stressed regime.
2. `quality.check_bars` on each regime before the stitch.
3. The driver stitches the closes, builds market returns, applies the withdrawal in calendar order, and applies it again to the reversed returns. `metrics.summary` scores the market path, the calendar-order withdrawal, and the reversed withdrawal. `metrics.drawdown` shows each trough.
4. `streaming.kalman_trend` on the log of the stitched index. The narrative compares the share of negative slopes before and after the stressed regime starts.
5. `streaming.rolling_zscore` on the market returns, before withdrawals.
6. `explain.alerts` for `kalman_slope`. A direction change is a sign change of the estimated slope. The narrative quotes the first alert, the first alert on or after the stressed regime, and the last alert, and it counts the rest. `explain.config_hash` checks the hash stored on the alert.
7. `engine.run` for buy-and-hold, for the same direction with vol targeting, and for the EMA overlay. The driver then withdraws the same dollars from the buy-and-hold returns and from the vol-targeted returns, and `metrics.summary` scores those two paths.
8. `engine.walk_forward` trains on 378 bars and tests on 126, choosing among EMA (10, 40), (20, 80), and (30, 120).
9. `metrics.pbo` on the three full-sample return columns, 8 splits.
10. `spectral.wavelet_mra` (db4, level 3) splits the whole return sample. The variances quoted in the narrative are arithmetic on the CLI component arrays. The decomposition sees the whole window, so it is hindsight, not an alert.
11. `engine.assert_causal` checks that the EMA overlay does not change past outputs when the future is removed or replaced with noise.
12. `ai.status` confirms the model explainer is off.

## How to read the output

Dollar balances and the total withdrawn are this driver's arithmetic and are labeled that way. CAGR, Sharpe, maxDD, and the other named fields are what the CLI returned for the series that was sent.

Sequence risk, in this scenario, is the gap between the calendar-order ending balance and the reversed-order ending balance. A high PBO and folds that pick different EMA settings are a warning that a research ranking on this invented path was unstable. Neither result is a withdrawal plan or an order.

One synthetic run is checked in at `examples/output/retiree/`.

The side-by-side of ignoring alerts versus the pre-registered rules is a separate study. See `docs/workflows/comparison.md`, `docs/ANALYSIS_REPORT.md`, and `examples/study/explorer.html`. The stress windows in that study are synthetic stand-ins.
