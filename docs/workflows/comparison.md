# Copyright 2026 Roy Woods

# Comparison workflow

This is the side-by-side study. The rule it uses is `docs/RESPONSE_RULE.md`, which was committed before any of these results.

## Baseline and rule

- Baseline: the starting mix never changes. Alerts are computed and then ignored.
- Rule: half of the risky sleeve moves to cash on a down-cross, and back on an up-cross, one bar later. Cash earns 2% a year. A position change costs 4 basis points.

Business starts at 70% risky and 30% cash (600,000). A down-cross moves the risky weight to 35%. The retiree starts fully invested (800,000) and a down-cross moves to 50% cash. The retiree withdraws 36,000 a year from both arms. A path is ruined when wealth reaches zero.

Helped means the rule ended with more wealth. Hurt means it ended with less. Both are reported. A milder worst drop does not cancel a lower ending wealth.

## Paths

- Three synthetic stand-ins for 2000–02, 2008–09, and 2022. See `docs/DATA_SOURCES.md`. The S&P tape is not in the repo.
- One thousand random paths, seed 20261212. Parameters are the ones already in the scenario specs and in `config/response_rule.json`.

```bash
riaguard-sims study --compare --out examples/study
```

`--paths` can run a smaller batch. The published report uses the pre-registered count of 1,000. The HTML file is stamped with the rule commit and the seed.

## What you can explore

Open `examples/study/explorer.html` in a browser. It does not load anything from the network. It does not animate.

- The path table opens on **Where the rule hurt**.
- Filters also show helped paths, paths where the money ran out, worse worst-drops, and the historical windows. Sort by the ending gap or the worst drop.
- Click a path for the full timeline when it was stored. Every hurt path, every ruin path, and every historical window is stored. Other paths keep a summary, plus the extremes and up to 24 helped paths. Timeline points inside the HTML file are rounded (wealth to the cent, drawdowns to 1e-5). The headline medians use the unrounded summaries. That is the size tradeoff: every failure is still openable, and the file stays one document.
- On the timeline: zoom with the wheel, drag to pan, pick a date range, switch wealth between linear and log, and jump to the start, the middle (the baseline's worst drop), and the end. The snapshot table shows portfolio value, worst drop so far, cash runway, and whether the money has run out.
- Toggle alert markers, the stress window, drawdown, volatility, cash runway, withdrawals, inflation, and the input-cost index. The line under the pointer lists the values. Alerts list `score`, `threshold`, and the EMA values.

Static PNG and SVG copies of the gap histogram, the 2008 window, and a hurt example are in `examples/study/charts/`.
