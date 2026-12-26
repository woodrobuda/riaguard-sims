# Example B — Catching overfitting before deployment

Copyright 2026 Roy Woods

**Analysis, not financial advice.** Hypothetical research only. riaguard never places orders.

## Three-minute walkthrough

Optimizing a walk-forward on Calmar, which is CAGR divided by the single worst drop, can make the selection window look safer. On the empirical study, that is what happened, and the holdout then got worse.

In selection, Calmar walk-forward beat Sharpe walk-forward: Calmar 0.60 versus 0.44, max drop -13.7% versus -17.5%. On the disjoint holdout, Calmar walk-forward degraded: Calmar 0.27 → 0.19, Sharpe 0.55 → 0.45, max drop -21.4% → -26.7%.

Selection PBO (CSCV) was 0.56: picking the top in-sample DSP grid name was no better than a coin flip out of sample. Holdout DSR was 0.77 for Sharpe walk-forward and 0.68 for Calmar walk-forward. Neither cleared 0.95. The selection Calmar winner `ema_cross(50, 150)` ranked last of 19 on holdout Calmar.

The live synthetic audit repeats the same gates on one seeded path with a disjoint selection slice and holdout slice. A synthetic seed can pass or fail a gate. The published overfitting finding is the empirical PR #5 holdout, not a promise that every synthetic path repeats those exact decimals.

## Empirical walk-forward, cited from riaguard PR #5

| Selector | Window | CAGR | Sharpe | Calmar | Max drop |
| --- | --- | --- | --- | --- | --- |
| WF Sharpe, gap 0 | selection | 7.7% | 0.75 | 0.44 | -17.5% |
| WF Sharpe, gap 0 | holdout | 5.8% | 0.55 | 0.27 | -21.4% |
| WF Calmar, gap 0 | selection | 8.2% | 0.80 | 0.60 | -13.7% |
| WF Calmar, gap 0 | holdout | 5.1% | 0.45 | 0.19 | -26.7% |
| WF Sharpe, gap 21 | holdout | 4.8% | 0.46 | 0.25 | -19.1% |
| WF Calmar, gap 21 | holdout | 4.3% | 0.39 | 0.16 | -26.7% |

![In-sample illusion vs out-of-sample reality](charts/b_insample_vs_oos.png)

![Overfitting diagnostic panel](charts/b_overfit_diagnostics.png)

## Advisor pre-deployment checklist

1. Pre-register rules and costs before looking at holdout.
2. Require causal signals, `delay >= 1`, and walk-forward out-of-sample stitching with switching costs.
3. Use a non-zero embargo (`gap=21`) or purged k-fold.
4. Stress costs at 2× inside selection.
5. Gate on DSR, PBO (CSCV), and parameter-neighborhood stability. Do not optimize on a single historical max-drawdown trough.

![riaguard vetting pipeline](charts/b_vetting_pipeline.png)

## Synthetic live audit

Seed `53100001`. Selection Sharpe winner `ema_cross(20, 100)`. Selection Calmar winner `kalman_slope(1e-05, 1e-07)`. Holdout Calmar rank of that Calmar winner: 5 of 19.

Synthetic selection PBO: 0.70. Synthetic holdout DSR: Sharpe-WF 1.00, Calmar-WF 1.00. 2× cost stress changed the Sharpe winner: False. Changed the Calmar winner: False.

| Selector | Window | CAGR | Sharpe | Calmar | Max drop |
| --- | --- | --- | --- | --- | --- |
| Sharpe WF, gap 0 | selection | 8.7% | 0.71 | 0.45 | -19.3% |
| Sharpe WF, gap 0 | holdout | 26.7% | 1.96 | 3.49 | -7.7% |
| Calmar WF, gap 0 | selection | 4.8% | 0.42 | 0.19 | -25.1% |
| Calmar WF, gap 0 | holdout | 26.4% | 1.94 | 3.45 | -7.7% |
| Sharpe WF, gap 21 | selection | 9.1% | 0.74 | 0.52 | -17.7% |
| Sharpe WF, gap 21 | holdout | 26.3% | 1.94 | 3.44 | -7.7% |
| Calmar WF, gap 21 | selection | 5.2% | 0.45 | 0.25 | -20.8% |
| Calmar WF, gap 21 | holdout | 26.1% | 1.92 | 3.41 | -7.7% |

Causal check on `ema_cross(50, 150)`: True. Purged k-fold folds on the selection slice: 5.

**Analysis, not financial advice.**
