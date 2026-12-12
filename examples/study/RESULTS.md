# Holdout results

Copyright 2026 Roy Woods

Not financial advice. This report compares a pre-registered illustration with a baseline that ignores alerts. It does not place orders and does not recommend a security or a transaction.

The full plain-language write-up is `docs/ANALYSIS_REPORT.md`. It is generated from `examples/study/holdout_results.json`.

Selection seed `30100000`. Holdout seed `40100000`. Freeze commit `9aeb2f31a5a28d014b3221a61abb0896c35e819f`. Engine `python`.

The 2000-02, 2008-09, and 2022 windows are synthetic stand-ins. License check date: 2026-12-12.

For Harborline Supply, a fictional small business, on the holdout, 4 of 5 rules had a negative median ending gap and 0 had a positive one. The highest median ending gap was severity_gate (thr01) at $0 (p10 -$72,666, p90 $0, hurt on 23.0% of paths). The lowest was fixed_share_on_direction (registered) at -$18,017.

For Jordan Hale, a fictional retiree, on the holdout, 3 of 5 rules had a negative median ending gap and 0 had a positive one. The highest median ending gap was vol_scaled (vol15_w63) at $0 (p10 -$116,580, p90 $113,885, hurt on 32.7% of paths). The lowest was fixed_share_on_direction (registered) at -$21,827.

## Harborline Supply, a fictional small business

| Rule | Point | Helped | Hurt | Gap median | p10 | p90 | Worst drop | Baseline drop | Ruin | Moves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed_share_on_direction | registered | 28.3% | 71.0% | -$18,017 | -$56,414 | $28,013 | -12.37% | -14.41% | 0.0% | 6 |
| gradual_steps | step25_floor0 | 28.7% | 70.6% | -$8,878 | -$28,550 | $14,090 | -13.19% | -14.41% | 0.0% | 6 |
| vol_scaled | vol15_w63 | 29.3% | 70.0% | -$7,089 | -$24,172 | $11,420 | -13.40% | -14.41% | 0.0% | 155.50 |
| timed_reentry | limit42 | 38.0% | 61.3% | -$9,735 | -$49,065 | $25,977 | -13.04% | -14.41% | 0.0% | 6 |
| severity_gate | thr01 | 6.9% | 23.0% | $0 | -$72,666 | $0 | -13.19% | -14.41% | 0.0% | 0 |

## Jordan Hale, a fictional retiree

| Rule | Point | Helped | Hurt | Gap median | p10 | p90 | Worst drop | Baseline drop | Ruin | Moves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed_share_on_direction | registered | 34.5% | 64.0% | -$21,827 | -$105,705 | $99,565 | -24.83% | -26.99% | 0.0% | 6 |
| gradual_steps | step25_floor0 | 35.9% | 62.6% | -$10,505 | -$51,939 | $50,363 | -25.64% | -26.99% | 0.0% | 6 |
| vol_scaled | vol15_w63 | 28.8% | 32.7% | $0 | -$116,580 | $113,885 | -25.75% | -26.99% | 0.0% | 49.50 |
| timed_reentry | limit42 | 41.0% | 57.5% | -$9,353 | -$79,287 | $67,172 | -25.73% | -26.99% | 0.0% | 6 |
| severity_gate | thr01 | 16.9% | 18.3% | $0 | -$98,823 | $64,776 | -23.67% | -26.99% | 0.0% | 0 |

