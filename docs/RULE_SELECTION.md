# Rule selection protocol

Copyright 2026 Roy Woods

This note is committed before any alternative rule is scored. It does not change `config/response_rule.json` or the reference rule from commit `19d9d37b3c44bff0382aed079de221f173ea207a`.

## Seeds

- Selection seed: `30100000`. Path i uses `30100000 + i` (200 paths, through `30100199`).
- Holdout seed: `40100000`. Path i uses `40100000 + i` (1,000 paths, through `40100999`).
- Those two ranges do not overlap. Neither overlaps the original published sample `20261212` through `20262211`.
- The holdout range is not used while a grid point is still being chosen.

The first draft of this file used `20261213` and `20261214`. Path i is `base + i`, so those bases collided with each other and with the published sample. This correction only separates the seeds. It is not a change chosen after seeing scores.

## How many paths

- Selection: 200 random paths per scenario.
- Holdout: 1,000 random paths per scenario.
- Each path is 504 bars starting 2016-01-04, with the same mu, sigma, and cycle settings as the reference rule file. Even retiree paths use the calm settings. Odd retiree paths use the stress settings. Path i uses seed `base_seed + i`.

## What "best" means

For one grid point, compute the median ending gap on the business selection paths and the median ending gap on the retiree selection paths. The score is the average of those two medians. Ending gap is rule ending wealth minus baseline ending wealth.

If two grid points tie, prefer the higher average of the two median `maxdd_gap` values. A larger max-drawdown gap means the rule's worst drop is milder relative to the baseline. If those also tie, keep the earlier point in the rule file.

The chosen point is written into a freeze file in a later commit. After that commit, the choice is not revised because of holdout results or historical-window results.

## What is reported later

Every rule, including the reference and the grid points that were not chosen, can appear in a research log. The headline table uses the frozen point of each alternative rule, plus the unchanged reference rule, on the holdout paths. Losers stay in the table.
