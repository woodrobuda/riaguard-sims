# Pre-registration for the validation examples

Copyright 2026 Roy Woods

**Analysis, not financial advice.**

This note locks the synthetic design used by `riaguard-sims validate` before the holdout seeds are scored. Empirical 2010–2026 figures are cited from riaguard PR #5 and are not retuned here.

## What is locked

- riaguard CLI commit `e0bf58eeb3cf6dda26407eb0ea721ce2137772c6`
- Delay of 1 bar. Delay 0 is rejected.
- Costs at 1×: 1 bp commission, 1 bp half-spread, 2 bp slippage. Sweep 0× / 1× / 2×.
- Example A selection seeds `52100001`–`52100004`. Holdout seeds `62100001`–`62100004`. The two sets do not overlap.
- Example B seed `53100001`. Warm-up 252 bars, selection 1008 bars, holdout 756 bars. The holdout slice is not used to pick a candidate.
- Example B grid: the 19 DSP names in `signals.DSP_GRIDS`.
- Walk-forward train 252, test 63, gaps 0 and 21.
- PBO uses 10 CSCV blocks on the selection slice. DSR uses 19 trials and a 0.95 gate.

The machine-readable lock is `src/riaguard_sims/specs/validation_prereg.json`.

## What these examples are not

The synthetic paths are not SPY, QQQ, or FX. They are seeded stand-ins so the audit can be rerun offline. The 2010–2026 market figures live in the archived PR #5 summary statistics.
