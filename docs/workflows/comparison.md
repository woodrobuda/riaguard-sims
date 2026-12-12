# Comparison workflow

Copyright 2026 Roy Woods

This is the side-by-side study. The reference rule is `docs/RESPONSE_RULE.md`, committed before any of these results. Alternative grids are `docs/rules/`. The selection protocol is `docs/RULE_SELECTION.md`. The frozen points are `config/rules_frozen.json`. The plain-language report is `docs/ANALYSIS_REPORT.md`.

## Baseline and rules

- Baseline: the starting mix never changes. Alerts are computed and then ignored.
- Reference rule: half of the risky sleeve moves to cash on a down-cross, and back on an up-cross, one bar later. Cash earns 2% a year. A position change costs 4 basis points.
- Gradual steps: each down-cross steps the risky weight down, and each up-cross steps it up, with a floor.
- Volatility-scaled: after a down-cross, the risky weight shrinks when recent volatility is high, using only returns already observed.
- Re-entry: the same half-cut as the reference, then a return after a time limit or on a faster 10/40 up-cross.
- Severity gate: the half-cut and the restore happen only when the alert score passes a threshold.

Business starts at 70% risky and 30% cash (600,000). The retiree starts fully invested (800,000) and withdraws 36,000 a year from both arms. A path is ruined when wealth reaches zero.

Helped means the rule ended with more wealth. Hurt means it ended with less. Both are reported. A milder worst drop does not cancel a lower ending wealth. Every rule stays in the table, including the ones that lost.

## Paths

- Three synthetic stand-ins for 2000–02, 2008–09, and 2022. See `docs/DATA_SOURCES.md`. They are not an S&P tape. French, Shiller, and FRED `SP500` were checked on 2026-12-12 and not copied in.
- Selection: 200 random paths, seed 30100000. This seed chooses the grid point. It is not the headline.
- Holdout: 1,000 random paths, seed 40100000. This seed is the headline. It was not used during selection.
- The original reference sample, seed 20261212, is unchanged and is not the holdout.

```bash
python -m riaguard_sims select-rules --engine python --out /tmp/selection
python -m riaguard_sims holdout --compare --report docs --out examples/study
```

The holdout command refuses to run if `config/rules_frozen.json` has uncommitted edits.

## What you can explore

Open `examples/study/explorer.html` in a browser. It does not load anything from the network. It does not animate. The page links to `docs/ANALYSIS_REPORT.md`.

- The comparison table lists every rule: helped and hurt rates, ending-gap median and p10/p90, worst-drop medians, ruin, and median moves.
- Choose a rule, or click its row, to compare that rule with the baseline on each path.
- The path table opens on **Where the rule hurt**.
- Filters also show helped paths, paths where the money ran out, worse worst-drops, and the historical windows.
- Summaries cover every path. A full timeline is stored for every synthetic stress window, every ruin path, the 40 largest shortfalls, and 8 of the largest gains. Timeline points inside the HTML file are rounded (wealth to the cent, drawdowns to 1e-5). The headline medians use the unrounded summaries.
- On the timeline: zoom with the wheel, drag to pan, pick a date range, switch wealth between linear and log, and jump to the start, the middle (the baseline's worst drop), and the end.
- Toggle alert markers, the stress window, drawdown, volatility, cash runway, withdrawals, inflation, and the input-cost index.

Static PNG and SVG copies from the original reference sample remain in `examples/study/charts/`. The analysis report embeds its own charts under `docs/analysis_charts/`.
