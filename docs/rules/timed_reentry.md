# Re-entry with a time limit or a faster signal

Copyright 2026 Roy Woods

This grid is committed before any result for this rule. It does not change the reference rule.

A down alert on `ema_cross` 20/80 cuts the risky weight to half the starting weight, one bar later, same as the reference shift of 0.5. Cash earns 2% a year. A weight change costs 4 basis points of the change.

The way back to the starting weight differs by grid point:

| Grid id | Re-entry |
|---|---|
| limit42 | Restore the starting weight 42 bars after the cut, even if 20/80 has not crossed up. An earlier up-cross on 20/80 still restores. |
| limit84 | The same, with 84 bars. |
| fast_10_40 | Also restore when `ema_cross` 10/40 crosses up, even if 20/80 is still down. An up-cross on 20/80 still restores. |

One of these three is chosen later, only on the selection seed in `docs/RULE_SELECTION.md`.
