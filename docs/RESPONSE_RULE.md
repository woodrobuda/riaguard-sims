# Response rule `fixed_share_on_direction`

Copyright 2026 Roy Woods

This rule was written down before any comparison results were generated. The machine-readable copy is `config/response_rule.json`. Those two files are the pre-registration. A later commit may implement the rule. It may not change these parameters to make the results look better. A bugfix that changes the rule needs its own commit and an explanation of the bug, not a performance note.

This is an educational illustration. It is not financial advice and not an order. riaguard only analyzes and alerts. The people in the scenarios are fictional.

## What is compared

Each path is run twice.

- **Baseline.** The starting mix stays put. Alerts are ignored. No money moves between the risky sleeve and cash because of an alert.
- **Rule.** A pre-registered share of the risky sleeve moves to cash when a downturn alert fires, and that share moves back when an up-cross fires.

The same prices, the same cash rate, the same costs, and the same withdrawals apply to both arms. The only difference is whether the alert changes the mix.

## Signal

The signal is `ema_cross` with parameters 20 and 80. That is the reserve alert already named in the business scenario. The same signal is used for the retiree, so the rule is one object rather than a different rule per persona. It was not selected by trying alternatives on these paths.

riaguard `explain.alerts` records each direction change. A **downturn alert** has `crossed` equal to `"down"`. An **up-cross** has `crossed` equal to `"up"`. The alert's `score`, `threshold`, and feature values are what the report shows as the reason. The threshold on this signal is 0. The score is the fast average divided by the slow average, minus one.

## Action

`shift_share` is 0.5. `delay_bars` is 1.

- Before any alert, and during EMA warm-up, the risky weight is the starting weight.
- On a downturn alert at bar t, the risky weight becomes `starting_risky_weight * (1 - shift_share)` beginning with the return on bar t+1. Half of the risky sleeve is the amount that moves to cash. The other half stays invested.
- On an up-cross at bar t, the risky weight returns to `starting_risky_weight` beginning with the return on bar t+1.
- A later alert of the same kind does not move the weight again. The weight is already at that target.
- An alert on the last bar has no following return, so the mix does not change.

Cash weight is one minus the risky weight. Cash earns `cash_annual_rate / 252` each bar. The rate is 0.02, a round planning assumption, not a yield fitted to a path.

When the risky weight changes, the bar where the new weight takes effect is charged `|change in weight| * per_side_bps / 10000`. Per-side cost is 4 basis points: commission 1, half-spread 1, slippage 2. Those are the cost inputs already in the scenario specs.

There is no leverage. The rule never sells short and never borrows.

## Scenario starting points

These match the existing scenario notionals. They are not new allocations chosen for this study.

- **Business.** Starting wealth is 600,000. Starting risky weight is 0.7 (420,000 of reserves and 180,000 of cash). Monthly operating outflow for the runway figure is 22,000. Runway months are cash dollars divided by 22,000. Cash dollars are wealth times the cash weight.
- **Retiree.** Starting wealth is 800,000. Starting risky weight is 1. The annual withdrawal is 36,000, taken as `36000 / 252` after each bar's return, from the whole portfolio, on both arms. The balance cannot pay more than it has. A path is ruined when wealth reaches zero. Retiree runway months are cash dollars divided by `36000 / 12`.

Random retiree paths reuse the two regimes already in the retiree spec. Even path numbers use the calm parameters (mu 0.00045, sigma 0.008). Odd path numbers use the stress parameters (mu -0.00015, sigma 0.022). Business random paths use the reserve parameters already in the business spec (mu 0.0004, sigma 0.012). Each path has 504 bars. The study seed is 20261212. Path i uses riaguard seed `20261212 + i`. The business input-cost series, which the rule does not read, uses seed `20261212 + i + 1000003` and the input-cost parameters already in the business spec. The default path count is 1,000. A CLI flag may ask for another count. The published report and the determinism test use this file.

## How a result is labeled

These labels were chosen before any path was scored.

- **Helped:** rule ending wealth is greater than baseline ending wealth.
- **Hurt:** rule ending wealth is less than baseline ending wealth.
- **Tie:** the two ending wealth figures are equal.
- **Milder drawdown:** the rule's max drawdown is greater than the baseline's (a less severe drop, because drawdown is negative or zero).
- **Worse drawdown:** the rule's max drawdown is more severe.
- **Middle snapshot:** the bar where the baseline wealth drawdown is at its worst. The start snapshot is bar 0. The end snapshot is the last bar.

The report states the helped rate and the hurt rate on ending wealth, the median and spread of the ending-wealth gap and of both max drawdowns, and the retiree ruin rate on each arm. A path can have a milder drawdown and a lower ending wealth. That case counts as hurt on the headline definition and is included, not dropped. It is the whipsaw or missed-recovery case this rule can produce, because cash earns 2% while the risky sleeve may rebound after an up-cross that arrives late.

Inflation of 0.025 a year and a 21-bar realized-volatility window are display factors only. They do not change the mix, the withdrawal, or the helped/hurt label. Real wealth for the overlay is nominal wealth divided by `(1 + 0.025 / 252)` raised to the bar number.

## What this rule will not do

It will not place a trade. It will not change its share, its signal, or its delay after the results are known. It will not use the input-cost index, inflation, or volatility as a trigger.
