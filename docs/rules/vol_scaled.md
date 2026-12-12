# Volatility-scaled exposure

Copyright 2026 Roy Woods

This grid is committed before any result for this rule. It does not change the reference rule.

The signal is still `ema_cross` 20/80. After a down alert, and until an up alert, the risky weight is the starting weight times `min(1, target_vol / trailing_vol)`. Trailing volatility is the annualized standard deviation of the risky simple returns over `vol_window` bars, using the same 252-bar year as the reference rule. Until the window is full, the weight stays at the starting weight. An up alert returns the weight to the starting weight. The change starts one bar after the alert. Cash earns 2% a year. A weight change costs 4 basis points of the change.

| Grid id | target annualized vol | window (bars) |
|---|---|---|
| vol10_w21 | 0.10 | 21 |
| vol15_w63 | 0.15 | 63 |

One of these two is chosen later, only on the selection seed in `docs/RULE_SELECTION.md`.
