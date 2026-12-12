# Copyright 2026 Roy Woods

# Data sources

The response rule does not read these series. They are the paths it is scored on.

## What is not in this repository

Daily S&P 500 levels are copyrighted by S&P Dow Jones Indices. The FRED series `SP500` carries that copyright and says reproduction is prohibited without S&P's written permission. FRED's own terms say a copyrighted series still belongs to its owner, and the St. Louis Fed cannot give permission to redistribute it. This private repository does not include that tape, those index levels, or any other copyrighted market history.

## Published facts used as calibration targets

The stand-ins are shaped to three published peak-to-trough declines and the weekdays between the published peak and trough dates. The figures below are the percent decline and the dates, not a price series. They are the figures in Yardeni Research, "S&P 500 Bear Markets Since 1928" (January 21, 2024), which cites Standard & Poor's for the underlying index. The same percents and dates are repeated in public bear-market tables.

| Window | Peak date | Trough date | Published decline |
|---|---|---|---|
| 2000-2002 | 2000-03-24 | 2002-10-09 | -49.1% |
| 2008-2009 | 2007-10-09 | 2009-03-09 | -56.8% |
| 2022 | 2022-01-03 | 2022-10-12 | -25.4% |

## How the stand-in is built

`src/riaguard_sims/stress.py` builds each window as follows. None of these choices is a response-rule parameter.

- Eighty weekdays before the peak are flat, so the EMA(20, 80) alert can leave warm-up on the peak date. The peak date itself is flat. The decline starts the next weekday.
- From the day after the peak through the trough, log returns are a constant step plus Gaussian noise. The noise scale is an annualized sigma of 0.22, 0.40, or 0.24 for the three windows, drawn from a fixed seed (20000324, 20071009, 20220103) with Python's `random.Random.gauss`. The segment is then rescaled so the peak-to-trough change equals the published decline exactly.
- The next 126 weekdays retrace half of that log decline, with the same kind of noise, rescaled so the retrace is exactly one half. The half retrace is there so a late return to the risky sleeve can miss part of a rebound. It was chosen as a round fraction before the rule was scored, and it is not a fitted recovery.

The rescaling changes the realized volatility of the decline. The study reports that realized volatility. It is not claimed to be a published realized-vol statistic. The noise sigmas are round inputs, not a copied volatility series.

The input-cost overlay on the business paths is a separate `data.synthetic_prices` series from riaguard. The rule does not read it.

## Random paths

One thousand paths per scenario, seed 20261212, 504 bars from 2016-01-04, from riaguard `data.synthetic_prices`. Business paths use the reserve parameters already in `specs/business.json`. Retiree even paths use the calm parameters in `specs/retiree.json`. Odd paths use the stress parameters. Seeds are `20261212 + i`. Tests call the local CLI. They do not download prices.
