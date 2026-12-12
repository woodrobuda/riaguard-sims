# Gradual steps

Copyright 2026 Roy Woods

This grid is committed before any result for this rule. It does not change the reference rule.

Each down alert reduces the risky weight by `step` times the starting risky weight. Each up alert raises it by the same amount. The weight never goes above the starting weight and never goes below `floor_fraction` times the starting weight. The change starts `delay_bars` (1) after the alert. Cash earns 2% a year. A weight change costs 4 basis points of the change.

The signal is `ema_cross` 20/80, the same signal as the reference rule.

| Grid id | step | floor fraction of starting weight |
|---|---|---|
| step25_floor0 | 0.25 | 0 |
| step25_floor25 | 0.25 | 0.25 |
| step50_floor0 | 0.50 | 0 |

One of these three is chosen later, only on the selection seed in `docs/RULE_SELECTION.md`.
