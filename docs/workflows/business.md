# Copyright 2026 Roy Woods

# Business simulation workflow

Harborline Supply is a fictional small business. The dollars in the scenario file are planning assumptions, not an account. Every price comes from `data.synthetic_prices` or from the offline `data.fetch` fallback. The driver never imports riaguard and never sets `allow_network` to true.

Spec: `src/riaguard_sims/specs/business.json`.

## What the owner is looking at

- A treasury-like cash sleeve, starting at $180,000 in the scenario, low drift and low volatility (seed 11, 504 bars from 2022-01-03).
- An investment-reserve sleeve, starting at $420,000, wider volatility (seed 21).
- An input-cost index with a planted 48-bar cycle plus noise (seed 31). The business in the story is exposed to that index and also holds the reserves.

A planning note in the spec says the owner wanted cash to cover 6 months of a $22,000 monthly operating outflow, and wanted to re-read the reserves if their drawdown reached -15%.

## Steps

The command is `riaguard-sims run business`. Each step is one JSON request.

1. `data.fetch` with `allow_network: false`. Confirms the socket stays closed. The source string is `synthetic (network disabled)`.
2. `data.synthetic_prices` for the cash sleeve, the reserves, and the input-cost index. The narrative quotes the first and last close.
3. `quality.check_bars` on each series. Unexpected sessions are weekday holidays on the approximate NYSE calendar. `ok` is about duplicates, order, missing numbers, non-positive prices, and OHLC consistency.
4. The driver scales each close series to the scenario notional and builds simple returns, including a blend that is the sum of the cash and reserve dollar paths. `metrics.summary` scores the cash sleeve, the reserves, and the blend. `metrics.drawdown` dates the reserve trough. `metrics.equity_curve` compounds the blend.
5. `streaming.kalman_hedge` regresses log reserves on log input costs. The last beta is the estimated co-movement. It is not a hedge instruction.
6. `streaming.kalman_trend` on log reserves. Sign changes of the slope are described as regime shifts of this synthetic index.
7. `streaming.rolling_zscore` (window 40) on reserve returns. Bars with absolute z of 2 or more are listed with the return on that bar.
8. `signals.compute` for an EMA cross (20, 80), then `explain.alerts` on symbol `RESERVES`. Each alert is a direction change: score, threshold, the two EMAs, a config hash, and the alert's own disclaimer. `explain.config_hash` recomputes that hash.
9. `engine.run` simulates a long-flat overlay and a buy-and-hold on the same reserve closes, with a one-bar delay and the scenario cost model (4 bps per side). `costs.apply` itemises the overlay's position changes. Nothing is sent to a broker.
10. `spectral.dominant_period` describes the input-cost sample (hindsight, whole window). `spectral.butter_lowpass` designs a causal low-pass, and `streaming.iir` applies it to the log input-cost index.
11. `ai.status` confirms the model explainer is off.

## How to read the output

Open `narrative.md` first. Backticked `name=value` tokens are the JSON encoding of a CLI field. `result.json` is the full request and response for every step. `transcript.txt` is the same story with arrays summarized.

The closing section, "What to consider next", compares the CLI figures with the planning note. It is educational. It is not an order and not financial advice.

One synthetic run is checked in at `examples/output/business/`.

The side-by-side of ignoring alerts versus the pre-registered rules is a separate study. See `docs/workflows/comparison.md`, `docs/ANALYSIS_REPORT.md`, and `examples/study/explorer.html`. The stress windows in that study are synthetic stand-ins.
