# Advisor workflow: vet a strategy with riaguard

Copyright 2026 Roy Woods

**Analysis, not financial advice.**

This is the step-by-step an advisor or a quant can follow before trusting a candidate. riaguard analyzes and alerts. It does not place a trade.

## Example A — costs and holdout

1. Write the rule, the instruments, the cost model, and the holdout dates down first.
2. Generate or load prices with the network left off unless you hold a license for the tape.
3. Ask riaguard to confirm the signal is causal and that delay is at least 1.
4. Score the candidate at 0× only as a diagnostic. The decision uses 1× realistic costs, then 2× stress.
5. Keep selection and holdout disjoint. Do not retune after the holdout is opened.
6. Put every loser in the table. A high-turnover sleeve that dies at 1× is a failed candidate.
7. If a low-turnover overlay has a smaller drawdown, say that the difference came from cash, and compare CAGR with the benchmark.

## Example B — overfitting gates

1. Pre-register the grid and the selector. Do not add names after seeing holdout ranks.
2. Stitch walk-forward out-of-sample returns and charge switching costs.
3. Repeat with `gap=21` or a purged k-fold embargo.
4. Re-score the grid at 2× costs inside selection. If the winner changes, the ranking is fragile.
5. Compute PBO (CSCV) and DSR. A PBO near 0.50 means the in-sample winner did not travel. A DSR below 0.95 does not clear the usual gate.
6. Check neighboring parameters. If the selection winner is an island, do not publish it as a stable setting.
7. Never choose a live rule because it optimized one historical max-drawdown trough.

## Reproduce

```bash
python -m riaguard_sims validate --engine python --out examples/validation --report docs
```
