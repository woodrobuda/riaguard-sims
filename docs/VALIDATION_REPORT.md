# Validation examples

Copyright 2026 Roy Woods

**Analysis, not financial advice.**

These two examples show how riaguard's cost-aware, anti-overfitting audit catches strategies that fail after realistic costs or after a disjoint holdout. Empirical 2010–2026 figures are cited from riaguard PR #5. Live figures are synthetic and reproducible offline.

# Example A — Strategy vetting and cost-drag reality check

Copyright 2026 Roy Woods

**Analysis, not financial advice.** Hypothetical research only. riaguard never places orders.

## Three-minute walkthrough

A strategy can look attractive before costs and still be a bad live candidate. This example shows that split in two layers.

On the 2019–2026 holdout from riaguard PR #5, clock/calendar FX posted a selection Sharpe of 1.53 at 0× costs, then a holdout CAGR of 2.1% at 0× and **-3.4% at 1×**. The 30-minute opening-range sleeve lost money even at 0× (-1.1%) and lost -13.0% at 1×. Daily dip/momentum went from 3.6% at 0× to -0.5% at 1×. The locked five-sleeve blend made -0.2% on selection and 0.7% on holdout at 1×, versus SPY 16.3%.

The low-turnover contrast is the 3-tranche 50/150/200-day SMA overlay on QQQ: about 13 trades a year on the holdout, CAGR 15.4% versus SPY 16.3%, Sharpe 0.99 versus 0.88, Calmar 0.86 versus 0.48, max drop -17.9% versus -33.7%. Holdout correlation to SPY was 0.62. That is a drawdown and risk-shape difference from sitting in cash. It is not extra wealth versus SPY, and it is not a low-correlation diversifier.

The live synthetic run repeats the same audit on seeded paths from `data.synthetic_prices`. Those paths are not a market tape. They exist so CI can rerun the workflow offline. On this locked seed the daily clock and range-break stand-ins lost money after 1× costs, and the SMA overlay also lost on the synthetic holdout. That synthetic loss stays in the table. The 2019–2026 QQQ overlay result is the empirical citation, not a claim that every SMA overlay wins on every path.

## Empirical holdout, cited from riaguard PR #5

Source: `docs/research/2026-12-25-four-strategy-calmar-report.md` and `2026-12-25-four-strategy-calmar-results.json` in `woodrobuda/riaguard`, merge commit `db8fb80423721a254209bb37a2d4084f6632ef43`. Selection window 2010-01-04 to 2018-12-31. Holdout 2019-01-01 to 2026-12-24. This repository stores derived summary statistics only, not the underlying Yahoo, FRED, or HistData prices.

| Sleeve | Holdout CAGR 0× | 1× | 2× | Holdout Sharpe 1× | Calmar 1× | Max drop 1× |
| --- | --- | --- | --- | --- | --- | --- |
| SPY buy-and-hold | 16.3% | 16.3% | 16.3% | 0.88 | 0.48 | -33.7% |
| Grok QQQ 3-tranche SMA 50/150/200 | 15.8% | 15.4% | 15.0% | 0.99 | 0.86 | -17.9% |
| Gemini daily dip/momentum | 3.6% | -0.5% | -4.4% | -0.05 | -0.02 | -21.5% |
| ChatGPT 30-min opening-range breakout | -1.1% | -13.0% | -23.4% | -2.72 | -0.19 | -67.1% |
| Claude clock/calendar FX | 2.1% | -3.4% | -8.6% | -1.10 | -0.12 | -27.7% |
| Locked 5-sleeve equal blend | 5.5% | 0.7% | -3.5% | 0.16 | 0.05 | -13.5% |

![Cost-drag comparison](validation_charts/a_cost_drag.png)

![Holdout risk-return and drawdown](validation_charts/a_holdout_risk_return.png)

## Regime-by-regime holdout

Regime labels in the empirical study are causal. A day can sit in more than one regime. Excess CAGR is sleeve minus SPY on the days in that label. SPY's high bear/drawdown figure is the rebound-heavy subset of days still at least 10% below the prior peak. It is not a buy-and-hold bear-market return. The QQQ overlay lagged those rebounds.

| Sleeve | Bull / low-vol | Bear / drawdown | High-rate / inflation | Sideways / choppy |
| --- | --- | --- | --- | --- |
| Grok QQQ 3-tranche SMA 50/150/200 | 3.3% | -10.8% | 0.1% | 24.9% |
| riaguard core (Sharpe walk-forward) | -2.2% | -29.6% | -10.0% | 2.3% |
| Gemini daily dip/momentum | -14.9% | -23.2% | -14.8% | -14.4% |
| ChatGPT 30-min opening-range breakout | -22.9% | -45.1% | -24.6% | -22.3% |
| Claude clock/calendar FX | -13.9% | -34.4% | -15.9% | -13.1% |
| Locked 5-sleeve equal blend | -10.3% | -28.9% | -13.1% | -5.5% |

![Regime heatmap](validation_charts/a_regime_heatmap.png)

## Synthetic live holdout, 1× costs

These figures come from the locked synthetic pre-registration. Selection seeds and holdout seeds do not overlap. Delay is 1 bar. Costs are 0× / 1× / 2× of 1 + 1 + 2 basis points per side.

| Sleeve | CAGR | Sharpe | Calmar | Max drop | Trades / year |
| --- | --- | --- | --- | --- | --- |
| SPY-like buy-and-hold | 9.1% | 0.58 | 0.45 | -20.1% | 0.3 |
| 3-tranche SMA overlay | -7.7% | -0.46 | -0.22 | -34.5% | 47.0 |
| riaguard Sharpe walk-forward | 8.1% | 0.62 | 0.37 | -21.8% | 14.0 |
| Daily dip stand-in | 8.7% | 0.74 | 0.63 | -13.8% | 53.0 |
| Daily range-break stand-in | -11.9% | -0.86 | -0.28 | -42.9% | 54.3 |
| Daily clock stand-in | -11.5% | -1.87 | -0.36 | -31.8% | 251.7 |
| Equal five-sleeve blend | -2.7% | -0.40 | -0.14 | -20.0% | 84.0 |

## Advisor workflow

1. Write the rule, the cost model, and the holdout window down before scoring.
2. Ask riaguard for causal signals and a one-bar delay. Reject delay 0.
3. Score 0× only as a diagnostic. Decide on 1×, then look at 2×.
4. Keep the disjoint holdout closed until the rule is frozen.
5. Put losers in the headline table. A high-turnover sleeve that dies at 1× is a failed candidate.
6. If a low-turnover overlay has a smaller drawdown, say whether that came from cash, and compare CAGR with the benchmark.

**Analysis, not financial advice.**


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

![In-sample illusion vs out-of-sample reality](validation_charts/b_insample_vs_oos.png)

![Overfitting diagnostic panel](validation_charts/b_overfit_diagnostics.png)

## Advisor pre-deployment checklist

1. Pre-register rules and costs before looking at holdout.
2. Require causal signals, `delay >= 1`, and walk-forward out-of-sample stitching with switching costs.
3. Use a non-zero embargo (`gap=21`) or purged k-fold.
4. Stress costs at 2× inside selection.
5. Gate on DSR, PBO (CSCV), and parameter-neighborhood stability. Do not optimize on a single historical max-drawdown trough.

![riaguard vetting pipeline](validation_charts/b_vetting_pipeline.png)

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


## Reproduce

```bash
python -m riaguard_sims validate --engine python --out examples/validation --report docs
```

**Analysis, not financial advice.**
