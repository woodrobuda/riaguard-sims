# Alert-severity gate

Copyright 2026 Roy Woods

This grid is committed before any result for this rule. It does not change the reference rule.

The signal is `ema_cross` 20/80. A down alert moves half the risky sleeve to cash only when the alert `score` is less than or equal to the negative of `score_threshold`. An up alert restores the starting weight only when `score` is greater than or equal to `score_threshold`. Any other direction-change alert is ignored and the previous weight stays. The change starts one bar after an alert that passes the gate. Cash earns 2% a year. A weight change costs 4 basis points of the change.

The score is the fast average divided by the slow average, minus one. The signal's own threshold remains 0. This gate is an extra level on top of that.

| Grid id | score threshold |
|---|---|
| thr01 | 0.01 |
| thr02 | 0.02 |
| thr05 | 0.05 |

One of these three is chosen later, only on the selection seed in `docs/RULE_SELECTION.md`.
