# Frozen rule points

Copyright 2026 Roy Woods

This file records the grid point chosen for each alternative rule. It was written after the selection seed was scored and before the holdout seed was scored. Do not change a point because of holdout results or historical-window results.

Selection seed: `30100000` (200 paths, through 30100199).
Holdout seed: `40100000` (1000 paths, through 40100999). The holdout seed was not used to pick these points.

The score is the average of the business median ending gap and the retiree median ending gap on the selection paths. A higher score is closer to a gain, or a smaller loss. If scores tie, the higher average median max-drawdown gap wins. If those also tie, the earlier point in the rule file wins.

The reference rule `fixed_share_on_direction` (commit `19d9d37b3c44bff0382aed079de221f173ea207a`) is not in this choice. Its parameters stay as pre-registered.

Python produced the scores below. Rust was run on the same selection paths and chose the same point for every rule.

## Chosen points

- `gradual_steps`: `step25_floor0`. Selection score -$11,890.15. Business median gap -$10,020.14. Retiree median gap -$13,760.16.
- `vol_scaled`: `vol15_w63`. Selection score -$3,614.38. Business median gap -$7,228.76. Retiree median gap $0.00.
- `timed_reentry`: `limit42`. Selection score -$12,696.07. Business median gap -$10,955.51. Retiree median gap -$14,436.64.
- `severity_gate`: `thr01`. Selection score $0.00. Business median gap $0.00. Retiree median gap $0.00.

## Ties the protocol broke

`gradual_steps` `step25_floor0` and `step25_floor25` had the same selection score and the same drawdown tie-break. The earlier point, `step25_floor0`, is the frozen one.

`severity_gate` `thr01`, `thr02`, and `thr05` each had a selection score of zero and a drawdown tie-break of zero. The earlier point, `thr01`, is the frozen one. The thresholds were not lowered after seeing that.

## Every selection score

| Rule | Point | Chosen | Score | Business median gap | Retiree median gap |
| --- | --- | --- | --- | --- | --- |
| gradual_steps | step25_floor0 | yes | -$11,890.15 | -$10,020.14 | -$13,760.16 |
| gradual_steps | step25_floor25 | no | -$11,890.15 | -$10,020.14 | -$13,760.16 |
| gradual_steps | step50_floor0 | no | -$24,125.10 | -$20,173.13 | -$28,077.07 |
| vol_scaled | vol15_w63 | yes | -$3,614.38 | -$7,228.76 | $0.00 |
| vol_scaled | vol10_w21 | no | -$14,328.22 | -$17,987.31 | -$10,669.12 |
| timed_reentry | limit42 | yes | -$12,696.07 | -$10,955.51 | -$14,436.64 |
| timed_reentry | fast_10_40 | no | -$17,441.76 | -$15,275.10 | -$19,608.43 |
| timed_reentry | limit84 | no | -$21,363.88 | -$18,704.16 | -$24,023.61 |
| severity_gate | thr01 | yes | $0.00 | $0.00 | $0.00 |
| severity_gate | thr02 | no | $0.00 | $0.00 | $0.00 |
| severity_gate | thr05 | no | $0.00 | $0.00 | $0.00 |

