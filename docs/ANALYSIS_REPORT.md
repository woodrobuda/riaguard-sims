# Analysis report

Copyright 2026 Roy Woods

Not financial advice. This report compares a pre-registered illustration with a baseline that ignores alerts. It does not place orders and does not recommend a security or a transaction.

Harborline Supply and Jordan Hale are fictional. Nothing in this report is an order.

## 1. Executive summary

The question is whether acting on a pre-registered alert left the fictional portfolio with more money at the end than ignoring the alert. Helped means the rule ended higher. Hurt means it ended lower. A smaller worst drop does not change that label.

For Harborline Supply, a fictional small business, on the holdout, 4 of 5 rules had a negative median ending gap and 0 had a positive one. The highest median ending gap was severity_gate (thr01) at $0 (p10 -$72,666, p90 $0, hurt on 23.0% of paths). The lowest was fixed_share_on_direction (registered) at -$18,017.

For Jordan Hale, a fictional retiree, on the holdout, 3 of 5 rules had a negative median ending gap and 0 had a positive one. The highest median ending gap was vol_scaled (vol15_w63) at $0 (p10 -$116,580, p90 $113,885, hurt on 32.7% of paths). The lowest was fixed_share_on_direction (registered) at -$21,827.

These headline figures are the holdout paths. The rule settings were chosen earlier, on a different seed (30100000), and then frozen in commit `9aeb2f31a5a28d014b3221a61abb0896c35e819f`. They were not changed after the holdout was scored.

## 2. The question being tested

Each path is run twice on the same prices. The baseline keeps the starting mix and ignores alerts. The rule may move part of the risky sleeve into cash, and later back, using only the pre-registered signal. The comparison is ending wealth, the worst drop, whether the money ran out, and how often the mix changed. riaguard analyzes and alerts. It does not place a trade.

## 3. The scenarios and the fictional people

Harborline Supply is a fictional business. The study starts it at $600,000, with 70% in the risky sleeve. The $22,000 monthly operating outflow is the divisor for the cash-runway display. It is not taken out of wealth on each bar. The input-cost series is drawn and shown, and the rules do not read it.

Jordan Hale is a fictional retiree. The study starts Jordan at $800,000, with 100% in the risky sleeve. Both arms withdraw $36,000 a year, split across 252 bars, after each bar's return. A path is ruined when wealth reaches zero. Even-numbered retiree paths use the calmer random settings. Odd-numbered paths use the stressed settings.

## 4. Data

Retrieval date for the license check: 2026-12-12.

No candidate series had terms that clearly allow this private repository to keep a copy. The Ken French data library is copyrighted by Eugene F. Fama and Kenneth R. French and is built from CRSP. Robert Shiller's monthly U.S. stock file is offered as a download for his books, the price series is an S&P average, and the page states no redistribution license. FRED's SP500 series is copyrighted by S&P Dow Jones Indices, which prohibits reproduction without its prior written permission, and FRED's own terms say the St. Louis Fed cannot give permission for a copyrighted series. The stress windows therefore stay synthetic stand-ins.

Status of the 2000-02, 2008-09, and 2022 windows: synthetic stand-in.

Random paths are synthetic as well. They are seeded Gaussian prices from the riaguard CLI, not a market tape. The selection seed is 30100000 (200 paths, through 30100199). The holdout seed is 40100000 (1000 paths, through 40100999). Each path has 504 bars starting 2016-01-04. Neither range overlaps the other, and neither overlaps the earlier published sample 20261212 through 20262211.

Sources that were read and not copied into this repository:

- FRED SP500 (not used). https://fred.stlouisfed.org/series/SP500 Notes on the series, read 2026-12-12: Copyright S&P Dow Jones Indices LLC. Reproduction of S&P 500 in any form is prohibited except with the prior written permission of S&P. FRED legal terms (https://fred.stlouisfed.org/legal) say a copyrighted series may be used for personal non-commercial use without the owner's permission, and that the Bank cannot grant that permission.
- Ken French data library (not used). https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html Page footer, read 2026-12-12: Copyright Eugene F. Fama and Kenneth R. French. The U.S. series are generated from CRSP files. The page does not grant redistribution into another repository.
- Robert Shiller online data (not used). http://www.econ.yale.edu/~shiller/data.htm Page text, read 2026-12-12: monthly U.S. stock prices, dividends, and earnings are available for download. Prices are monthly averages of daily closing prices from the sources in Shiller's books. The page does not state a license that allows redistribution.

Daily bars were not clearly allowed for redistribution, and neither were the monthly files. The stress windows stay on the synthetic weekday stand-ins already in the code. Those stand-ins are regenerated from fixed seeds. Tests do not download them.

## 5. Each response rule

The reference rule was committed before any comparison. Each alternative grid was committed before any score for that rule. The chosen grid point, where a rule has a grid, was frozen before the holdout.

### fixed_share_on_direction

This is the reference rule, left unchanged. When the 20-day average crosses below the 80-day average, half of the risky sleeve moves to cash on the next bar. When the 20-day average crosses back above the 80-day average, the original mix is restored on the next bar. It does not scale the cut, wait for a larger score, or return early.

Pre-registration commit: `19d9d37b3c44bff0382aed079de221f173ea207a`. Headline point: registered parameters, not re-selected.

### gradual_steps

Instead of cutting the risky sleeve in half at once, this rule steps it down after each down-cross and steps it back up after each up-cross. The step is a fraction of the starting risky weight. A floor stops the weight from falling further. The same 20/80 signal and the same one-bar delay apply.

Pre-registration commit: `53a640084e9cfabe5e3698e25eb8784b939f27f9`. Headline point: step25_floor0.

### vol_scaled

After a down-cross, and until an up-cross, the risky weight is the starting weight times the smaller of 1 and a target volatility divided by recent volatility. Recent volatility uses only returns that have already happened. Until that window is full, the weight stays at the start. An up-cross restores the starting weight.

Pre-registration commit: `3496cb00ca816baaf75a4e0dd0690e26c72a05c5`. Headline point: vol15_w63.

### timed_reentry

A down-cross still cuts the risky weight in half, as in the reference rule. The way back differs. A time-limit point restores the starting weight after a fixed number of bars even if the 20/80 signal has not crossed up. The faster-signal point also restores the starting weight when a 10/40 average crosses up.

Pre-registration commit: `8925f528787121a804e88e3dc5f5f71d9f918fe4`. Headline point: limit42.

### severity_gate

Direction changes are ignored unless the alert score is far enough from zero. A down-cross cuts the risky weight in half only when the score is at or below the negative of the threshold. An up-cross restores the starting weight only when the score is at or above the threshold. Smaller crosses leave the mix where it was.

Pre-registration commit: `2b16c2764699f5b12771d427dbc5921f9b2dda90`. Headline point: thr01.

## 6. Method

The baseline pays no trading cost because the mix never changes. The rule pays 4 basis points of the absolute change in the risky weight on the bar the new weight takes effect. Cash earns 2% a year, split across 252 bars, on the uninvested share. A change starts 1 bar after the alert.

Grid points were scored only on the selection seed. For each alternative rule, the chosen point is the one with the highest average, across the business and the retiree, of the median ending gap. A tie would prefer a milder worst drop, and then the earlier point in the rule file. The reference rule was not put through that choice. The holdout seed was not used while a point was still open. After commit `9aeb2f31a5a28d014b3221a61abb0896c35e819f`, the points stayed put.

Selection-set scores, which are not the headline, were:

- gradual_steps step25_floor0 (chosen): average median gap -$11,890; business median gap -$10,020; retiree median gap -$13,760.
- gradual_steps step25_floor25 (not chosen): average median gap -$11,890; business median gap -$10,020; retiree median gap -$13,760.
- gradual_steps step50_floor0 (not chosen): average median gap -$24,125; business median gap -$20,173; retiree median gap -$28,077.
- vol_scaled vol15_w63 (chosen): average median gap -$3,614; business median gap -$7,229; retiree median gap $0.
- vol_scaled vol10_w21 (not chosen): average median gap -$14,328; business median gap -$17,987; retiree median gap -$10,669.
- timed_reentry limit42 (chosen): average median gap -$12,696; business median gap -$10,956; retiree median gap -$14,437.
- timed_reentry fast_10_40 (not chosen): average median gap -$17,442; business median gap -$15,275; retiree median gap -$19,608.
- timed_reentry limit84 (not chosen): average median gap -$21,364; business median gap -$18,704; retiree median gap -$24,024.
- severity_gate thr01 (chosen): average median gap $0; business median gap $0; retiree median gap $0.
- severity_gate thr02 (not chosen): average median gap $0; business median gap $0; retiree median gap $0.
- severity_gate thr05 (not chosen): average median gap $0; business median gap $0; retiree median gap $0.

The published figures were produced by the python CLI (riaguard `e0bf58eeb3cf6dda26407eb0ea721ce2137772c6`). Rust was run on the same study. Python and Rust produced the same path summaries under the study tolerances.

Engine check: difference list is empty.

The HTML explorer stores a summary for every path. A full timeline is stored for every synthetic stress window, every ruin path, the 40 largest shortfalls, and 8 paths where the rule finished furthest ahead. Headline medians use every path. Opening a chart is limited to the stored timelines so the one-file explorer stays a single document.

## 7. Results by rule

Ending gap is rule ending wealth minus baseline ending wealth. A negative number means the rule finished with less. Worst drop is the deepest decline from a peak (more negative is worse). Ruin is the share of paths that reached zero. Moves is the median number of times the risky weight changed.

### Harborline Supply, a fictional small business

| Rule | Point | Helped | Hurt | Gap median | p10 | p90 | Worst drop | Baseline drop | Ruin | Moves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed_share_on_direction | registered | 28.3% | 71.0% | -$18,017 | -$56,414 | $28,013 | -12.37% | -14.41% | 0.0% | 6 |
| gradual_steps | step25_floor0 | 28.7% | 70.6% | -$8,878 | -$28,550 | $14,090 | -13.19% | -14.41% | 0.0% | 6 |
| vol_scaled | vol15_w63 | 29.3% | 70.0% | -$7,089 | -$24,172 | $11,420 | -13.40% | -14.41% | 0.0% | 155.50 |
| timed_reentry | limit42 | 38.0% | 61.3% | -$9,735 | -$49,065 | $25,977 | -13.04% | -14.41% | 0.0% | 6 |
| severity_gate | thr01 | 6.9% | 23.0% | $0 | -$72,666 | $0 | -13.19% | -14.41% | 0.0% | 0 |

![Median ending gap by rule, business](analysis_charts/median_gap_business.png)

![Share of paths the rule hurt, business](analysis_charts/hurt_rate_business.png)

fixed_share_on_direction (registered): helped 283 of 1000 (28.3%), hurt 710 (71.0%), ties 7. Median ending gap -$18,017 (p10 -$56,414, p90 $28,013). Median worst drop -12.37% with the rule and -14.41% if alerts were ignored. Milder worst drop on 804 paths, of which 521 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 6, median turnover 2.1000.

gradual_steps (step25_floor0): helped 287 of 1000 (28.7%), hurt 706 (70.6%), ties 7. Median ending gap -$8,878 (p10 -$28,550, p90 $14,090). Median worst drop -13.19% with the rule and -14.41% if alerts were ignored. Milder worst drop on 849 paths, of which 562 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 6, median turnover 1.0500.

vol_scaled (vol15_w63): helped 293 of 1000 (29.3%), hurt 700 (70.0%), ties 7. Median ending gap -$7,089 (p10 -$24,172, p90 $11,420). Median worst drop -13.40% with the rule and -14.41% if alerts were ignored. Milder worst drop on 852 paths, of which 559 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 155.50, median turnover 1.8829.

timed_reentry (limit42): helped 380 of 1000 (38.0%), hurt 613 (61.3%), ties 7. Median ending gap -$9,735 (p10 -$49,065, p90 $25,977). Median worst drop -13.04% with the rule and -14.41% if alerts were ignored. Milder worst drop on 756 paths, of which 383 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 6, median turnover 2.1000.

severity_gate (thr01): helped 69 of 1000 (6.9%), hurt 230 (23.0%), ties 701. Median ending gap $0 (p10 -$72,666, p90 $0). Median worst drop -13.19% with the rule and -14.41% if alerts were ignored. Milder worst drop on 267 paths, of which 198 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 0, median turnover 0.0000.

### Jordan Hale, a fictional retiree

| Rule | Point | Helped | Hurt | Gap median | p10 | p90 | Worst drop | Baseline drop | Ruin | Moves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed_share_on_direction | registered | 34.5% | 64.0% | -$21,827 | -$105,705 | $99,565 | -24.83% | -26.99% | 0.0% | 6 |
| gradual_steps | step25_floor0 | 35.9% | 62.6% | -$10,505 | -$51,939 | $50,363 | -25.64% | -26.99% | 0.0% | 6 |
| vol_scaled | vol15_w63 | 28.8% | 32.7% | $0 | -$116,580 | $113,885 | -25.75% | -26.99% | 0.0% | 49.50 |
| timed_reentry | limit42 | 41.0% | 57.5% | -$9,353 | -$79,287 | $67,172 | -25.73% | -26.99% | 0.0% | 6 |
| severity_gate | thr01 | 16.9% | 18.3% | $0 | -$98,823 | $64,776 | -23.67% | -26.99% | 0.0% | 0 |

![Median ending gap by rule, retiree](analysis_charts/median_gap_retiree.png)

![Share of paths the rule hurt, retiree](analysis_charts/hurt_rate_retiree.png)

fixed_share_on_direction (registered): helped 345 of 1000 (34.5%), hurt 640 (64.0%), ties 15. Median ending gap -$21,827 (p10 -$105,705, p90 $99,565). Median worst drop -24.83% with the rule and -26.99% if alerts were ignored. Milder worst drop on 731 paths, of which 387 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 6, median turnover 3.0000.

gradual_steps (step25_floor0): helped 359 of 1000 (35.9%), hurt 626 (62.6%), ties 15. Median ending gap -$10,505 (p10 -$51,939, p90 $50,363). Median worst drop -25.64% with the rule and -26.99% if alerts were ignored. Milder worst drop on 799 paths, of which 441 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 6, median turnover 1.5000.

vol_scaled (vol15_w63): helped 288 of 1000 (28.8%), hurt 327 (32.7%), ties 385. Median ending gap $0 (p10 -$116,580, p90 $113,885). Median worst drop -25.75% with the rule and -26.99% if alerts were ignored. Milder worst drop on 442 paths, of which 164 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 49.50, median turnover 1.1060.

timed_reentry (limit42): helped 410 of 1000 (41.0%), hurt 575 (57.5%), ties 15. Median ending gap -$9,353 (p10 -$79,287, p90 $67,172). Median worst drop -25.73% with the rule and -26.99% if alerts were ignored. Milder worst drop on 704 paths, of which 296 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 6, median turnover 3.0000.

severity_gate (thr01): helped 169 of 1000 (16.9%), hurt 183 (18.3%), ties 648. Median ending gap $0 (p10 -$98,823, p90 $64,776). Median worst drop -23.67% with the rule and -26.99% if alerts were ignored. Milder worst drop on 327 paths, of which 158 still ended lower. Ruin: baseline 0 (0.0%), rule 0 (0.0%). Median number of weight changes 0, median turnover 0.0000.

## 8. Where each rule helped and where it cost something

The largest shortfall below is the holdout path with the lowest ending gap for that rule. The largest gain is the path with the highest ending gap. Both are seeded random paths, not a market tape.

![A holdout path where fixed_share_on_direction finished lower, business](analysis_charts/loss_example.png)

The chart is business path r0703 under fixed_share_on_direction. Ending gap -$104,768. Worst drop -10.85% with the rule and -10.85% if the alerts were ignored.

### Harborline Supply, a fictional small business

- fixed_share_on_direction cost the most on path r0703: ending gap -$104,768 after 10 moves (turnover 3.5000) and 11 alerts. Worst drop -10.85% versus -10.85%. The displayed worst drops match; the rule is only a hair deeper.
- fixed_share_on_direction gained the most on path r0187: ending gap $109,316 after 1 move. Worst drop -25.51% versus -40.79%.
- gradual_steps cost the most on path r0703: ending gap -$53,692 after 10 moves (turnover 1.7500) and 11 alerts. Worst drop -10.85% versus -10.85%. The displayed worst drops match; the rule is only a hair deeper.
- gradual_steps gained the most on path r0187: ending gap $52,519 after 1 move. Worst drop -33.55% versus -40.79%.
- vol_scaled cost the most on path r0118: ending gap -$47,656 after 137 moves (turnover 2.7777) and 13 alerts. Worst drop -13.55% versus -11.90%. The shortfall came with a deeper worst drop.
- vol_scaled gained the most on path r0187: ending gap $49,533 after 259 moves. Worst drop -34.00% versus -40.79%.
- timed_reentry cost the most on path r0703: ending gap -$104,768 after 10 moves (turnover 3.5000) and 11 alerts. Worst drop -10.85% versus -10.85%. The displayed worst drops match; the rule is only a hair deeper.
- timed_reentry gained the most on path r0650: ending gap $66,584 after 8 moves. Worst drop -17.74% versus -23.27%.
- severity_gate cost the most on path r0672: ending gap -$322,306 after 1 move (turnover 0.3500) and 2 alerts. Worst drop -14.68% versus -16.28%. The shortfall came with a milder worst drop.
- severity_gate gained the most on path r0489: ending gap $70,704 after 1 move. Worst drop -15.18% versus -27.98%.

### Jordan Hale, a fictional retiree

- fixed_share_on_direction cost the most on path r0887: ending gap -$432,771 after 12 moves (turnover 6.0000) and 13 alerts. Worst drop -33.81% versus -22.59%. The shortfall came with a deeper worst drop.
- fixed_share_on_direction gained the most on path r0187: ending gap $322,048 after 1 move. Worst drop -61.83% versus -82.33%.
- gradual_steps cost the most on path r0887: ending gap -$233,816 after 12 moves (turnover 3.0000) and 13 alerts. Worst drop -25.04% versus -22.59%. The shortfall came with a deeper worst drop.
- gradual_steps gained the most on path r0187: ending gap $137,033 after 1 move. Worst drop -73.88% versus -82.33%.
- vol_scaled cost the most on path r0887: ending gap -$476,518 after 84 moves (turnover 7.1825) and 13 alerts. Worst drop -35.66% versus -22.59%. The shortfall came with a deeper worst drop.
- vol_scaled gained the most on path r0187: ending gap $400,548 after 263 moves. Worst drop -56.57% versus -82.33%.
- timed_reentry cost the most on path r0887: ending gap -$432,771 after 12 moves (turnover 6.0000) and 13 alerts. Worst drop -33.81% versus -22.59%. The shortfall came with a deeper worst drop.
- timed_reentry gained the most on path r0261: ending gap $255,644 after 4 moves. Worst drop -38.81% versus -47.55%.
- severity_gate cost the most on path r0057: ending gap -$881,008 after 1 move (turnover 0.5000) and 6 alerts. Worst drop -38.66% versus -39.63%. The shortfall came with a milder worst drop.
- severity_gate gained the most on path r0585: ending gap $216,574 after 1 move. Worst drop -52.46% versus -73.92%.

## 9. Historical periods

These three windows are synthetic stand-ins. They are shaped to published peak dates, trough dates, and peak-to-trough declines. They are not an S&P tape, and they are not the random-path sample. Every rule, including the reference, is scored on the same three windows.

![Ending gap on the synthetic stress windows](analysis_charts/historical_gaps.png)

### Harborline Supply, a fictional small business

| Rule | Window | Ending gap | Label | Rule worst drop | Baseline worst drop |
| --- | --- | --- | --- | --- | --- |
| fixed_share_on_direction | h-2000 2000-2002 | $83,049 | helped | -24.55% | -40.52% |
| fixed_share_on_direction | h-2008 2008-2009 | $92,052 | helped | -40.10% | -53.47% |
| fixed_share_on_direction | h-2022 2022 | $45,286 | helped | -17.85% | -26.78% |
| gradual_steps | h-2000 2000-2002 | $40,661 | helped | -32.92% | -40.52% |
| gradual_steps | h-2008 2008-2009 | $48,098 | helped | -47.09% | -53.47% |
| gradual_steps | h-2022 2022 | $22,437 | helped | -22.41% | -26.78% |
| vol_scaled | h-2000 2000-2002 | $65,177 | helped | -30.64% | -40.52% |
| vol_scaled | h-2008 2008-2009 | $125,085 | helped | -32.10% | -53.47% |
| vol_scaled | h-2022 2022 | $27,593 | helped | -21.68% | -26.78% |
| timed_reentry | h-2000 2000-2002 | $30,545 | helped | -35.29% | -40.52% |
| timed_reentry | h-2008 2008-2009 | $16,667 | helped | -53.47% | -53.47% |
| timed_reentry | h-2022 2022 | $24,087 | helped | -23.56% | -26.78% |
| severity_gate | h-2000 2000-2002 | $0 | tie | -40.52% | -40.52% |
| severity_gate | h-2008 2008-2009 | $0 | tie | -53.47% | -53.47% |
| severity_gate | h-2022 2022 | $0 | tie | -26.78% | -26.78% |

### Jordan Hale, a fictional retiree

| Rule | Window | Ending gap | Label | Rule worst drop | Baseline worst drop |
| --- | --- | --- | --- | --- | --- |
| fixed_share_on_direction | h-2000 2000-2002 | $135,381 | helped | -43.87% | -61.06% |
| fixed_share_on_direction | h-2008 2008-2009 | $176,965 | helped | -53.69% | -68.43% |
| fixed_share_on_direction | h-2022 2022 | $82,437 | helped | -27.08% | -38.41% |
| gradual_steps | h-2000 2000-2002 | $65,433 | helped | -53.09% | -61.06% |
| gradual_steps | h-2008 2008-2009 | $90,816 | helped | -61.57% | -68.43% |
| gradual_steps | h-2022 2022 | $40,632 | helped | -32.93% | -38.41% |
| vol_scaled | h-2000 2000-2002 | $106,049 | helped | -50.39% | -61.06% |
| vol_scaled | h-2008 2008-2009 | $240,481 | helped | -44.31% | -68.43% |
| vol_scaled | h-2022 2022 | $49,678 | helped | -32.01% | -38.41% |
| timed_reentry | h-2000 2000-2002 | $49,458 | helped | -55.19% | -61.06% |
| timed_reentry | h-2008 2008-2009 | $33,561 | helped | -68.07% | -68.43% |
| timed_reentry | h-2022 2022 | $42,941 | helped | -34.37% | -38.41% |
| severity_gate | h-2000 2000-2002 | $0 | tie | -61.06% | -61.06% |
| severity_gate | h-2008 2008-2009 | $0 | tie | -68.43% | -68.43% |
| severity_gate | h-2022 2022 | $0 | tie | -38.41% | -38.41% |

## 10. Limitations and threats to validity

The random paths and the stress windows are synthetic. A result here is not a result on a tradable index. The stress windows are smoothed toward a published decline and then given Gaussian noise, so they do not have the day-to-day jumps of a real bear market.

The alert is one moving-average cross. Other signals could rank the rules differently. The selection set is 200 paths. A different selection sample could have frozen a different grid point. The holdout was not used to change that choice, which avoids one kind of overfitting and does not remove model risk.

There are no taxes, no fees beyond the flat 4 basis-point charge, no bid that moves with trade size, and no gap between the alert and a real broker. Cash earns a constant 2%. Inflation is drawn on the explorer and does not change the mix or the ending-wealth label. The business outflow is a runway label, not a cash expense taken from the portfolio. The retiree's withdrawal does not change with markets.

Helped and hurt are about ending wealth on these paths. A rule can lose ending wealth and still show a milder worst drop. That case is counted as hurt and is included. Median results hide the tails; the p10, the p90, and the worked loss on each rule are there so the tails stay visible. Losers stay in the table.

## 11. How to reproduce it, and how to explore it

The rule files under `config/rules/` and `config/response_rule.json` are the pre-registration. `config/rules_frozen.json` is the freeze. The holdout command refuses to run if that freeze file has uncommitted edits.

```
python -m riaguard_sims select-rules --engine python --out /tmp/selection
python -m riaguard_sims holdout --compare --out examples/study
python -m riaguard_sims analysis-report --results examples/study/holdout_results.json --out docs
```

Selection seed 30100000. Holdout seed 40100000. Freeze commit `9aeb2f31a5a28d014b3221a61abb0896c35e819f`.

Open `examples/study/explorer.html` in a browser. It is one file. It does not load a script, a font, or a data file from the network, and it does not animate. The comparison table at the top lists every rule. Choosing a rule, or clicking its row, switches the path table and the timeline. The path table opens on where that rule hurt. Summaries cover every path. Full timelines cover the stress windows, the ruin paths, and the extreme ending gaps described above.

This report is `docs/ANALYSIS_REPORT.md`, with `docs/ANALYSIS_REPORT.docx` and `docs/ANALYSIS_REPORT.pdf` written from the same text.

## 12. Not financial advice

Not financial advice. This report compares a pre-registered illustration with a baseline that ignores alerts. It does not place orders and does not recommend a security or a transaction.

The output is a suggestion of what the pre-registered illustration did on synthetic paths. It is not a recommendation to buy, sell, or hold any security, and it is not advice about Harborline Supply or Jordan Hale, because those are not real accounts.
