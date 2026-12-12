# Data sources

Copyright 2026 Roy Woods

The response rules do not read a market tape. The stress windows below are **synthetic stand-ins**. They are labeled that way in the explorer, the charts, the results note, and the analysis report.

Retrieval date for the license check: 2026-12-12.

## Terms that were read

These pages were read on 2026-12-12. None of them clearly allows this private repository to keep a copy of the series.

| Source | URL | What the terms say | Used? |
|---|---|---|---|
| FRED `SP500` | https://fred.stlouisfed.org/series/SP500 | The series notes say Copyright S&P Dow Jones Indices LLC. Reproduction of the S&P 500 in any form is prohibited except with the prior written permission of S&P. | No |
| FRED legal terms | https://fred.stlouisfed.org/legal | A copyrighted series is owned by a third party. For anything other than personal, non-commercial use, the data owner must give permission. The Federal Reserve Bank of St. Louis cannot give that permission. | No |
| Ken French data library | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html | The page footer says Copyright Eugene F. Fama and Kenneth R. French. The U.S. series are generated from CRSP. The page does not grant redistribution into another repository. | No |
| Robert Shiller online data | http://www.econ.yale.edu/~shiller/data.htm | The page says the monthly U.S. stock series is available for download. Prices are monthly averages of daily closing prices from the sources in Shiller's books. The page does not state a license that allows redistribution. | No |

Daily data was not clearly allowed, and neither was committing the monthly Shiller or French files. The stress windows stay synthetic stand-ins.

## Published facts used as calibration targets

The stand-ins are shaped to three published peak-to-trough declines and the weekdays between the published peak and trough dates. The figures below are the percent decline and the dates, not a price series. They are the figures in Yardeni Research, "S&P 500 Bear Markets Since 1928" (January 21, 2024), which cites Standard & Poor's for the underlying index. The same percents and dates are repeated in public bear-market tables. This repository does not include the index levels.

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

The input-cost overlay on the business paths is a separate `data.synthetic_prices` series from riaguard. The rule does not read it. `stress.py` rebuilds the three stand-ins from the fixed seeds above. Tests do not download them.

## Random paths

The original reference-rule sample is one thousand paths per scenario, seed 20261212, 504 bars from 2016-01-04, from riaguard `data.synthetic_prices`. Path i uses seed `20261212 + i`.

The later rule comparison uses two other ranges, written down before any alternative rule was scored. Selection uses seed 30100000 (200 paths, through 30100199). Holdout uses seed 40100000 (1,000 paths, through 40100999). Those ranges do not overlap each other or the original sample. Business paths use the reserve parameters already in `specs/business.json`. Retiree even paths use the calm parameters in `specs/retiree.json`. Odd paths use the stress parameters. Tests call the local CLI. They do not download prices.
