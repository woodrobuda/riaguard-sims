# Reference-rule sample

Copyright 2026 Roy Woods

This file is the original reference-rule study on seed 20261212. It is not the later holdout. The holdout comparison is `docs/ANALYSIS_REPORT.md`.

# Study results

Copyright 2026 Roy Woods

Not financial advice. This report compares a pre-registered illustration with a baseline that ignores alerts. It does not place orders and does not recommend a security or a transaction.

Rule `fixed_share_on_direction` was pre-registered in commit `19d9d37b3c44bff0382aed079de221f173ea207a`.
Random-path seed `20261212`. Engine that produced these figures: `python`.

Helped means the rule ended with more wealth than the baseline. Hurt means it ended with less.
A milder worst drop can still count as hurt when the ending wealth is lower. Those paths are included.

Every path keeps a full-precision summary. Full timelines are stored for every hurt path, every ruin path, every historical window, the best and worst endings, the worst drawdowns, and up to 24 helped paths. Timeline series inside the HTML file are rounded (wealth to the cent, drawdowns to 1e-5) so one file can hold every failure. The medians below are from the unrounded summaries.

## business

Random paths: 1000.
Helped: 306 (30.6%).
Hurt: 688 (68.8%).
Ties: 6.
Ending wealth gap (rule minus baseline): median $-16,718, p10 $-51,594, p90 $26,300.
Baseline ending wealth: median $700,504, p10 $549,411, p90 $885,455.
Rule ending wealth: median $682,063, p10 $550,175, p90 $858,562.
Baseline worst drop: median -14.40%, p10 -23.16%, p90 -9.40%.
Rule worst drop: median -12.15%, p10 -18.21%, p90 -8.81%.
Milder worst drop: 816 (81.6%).
Worse worst drop: 128 (12.8%).
Hurt and still a milder worst drop: 510.
Ruin, baseline: 0 (0.0%).
Ruin, rule: 0 (0.0%).

Historical windows: helped 3, hurt 0, of 3.

- h-2000 (2000-2002): ending gap $83,049, baseline drop -40.52%, rule drop -24.55%, helped, alerts 10.
- h-2008 (2008-2009): ending gap $92,052, baseline drop -53.47%, rule drop -40.10%, helped, alerts 4.
- h-2022 (2022): ending gap $45,286, baseline drop -26.78%, rule drop -17.85%, helped, alerts 3.

## retiree

Random paths: 1000.
Helped: 376 (37.6%).
Hurt: 608 (60.8%).
Ties: 16.
Ending wealth gap (rule minus baseline): median $-17,727, p10 $-114,395, p90 $92,701.
Baseline ending wealth: median $840,012, p10 $416,149, p90 $1,188,564.
Rule ending wealth: median $812,045, p10 $474,431, p90 $1,146,304.
Baseline worst drop: median -26.62%, p10 -59.77%, p90 -10.27%.
Rule worst drop: median -24.33%, p10 -51.38%, p90 -9.89%.
Milder worst drop: 749 (74.9%).
Worse worst drop: 209 (20.9%).
Hurt and still a milder worst drop: 373.
Ruin, baseline: 0 (0.0%).
Ruin, rule: 0 (0.0%).

Historical windows: helped 3, hurt 0, of 3.

- h-2000 (2000-2002): ending gap $135,381, baseline drop -61.06%, rule drop -43.87%, helped, alerts 10.
- h-2008 (2008-2009): ending gap $176,965, baseline drop -68.43%, rule drop -53.69%, helped, alerts 4.
- h-2022 (2022): ending gap $82,437, baseline drop -38.41%, rule drop -27.08%, helped, alerts 3.

