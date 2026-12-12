# riaguard-sims user manual

Copyright 2026 Roy Woods

**Not financial advice.** riaguard-sims is an educational driver for synthetic analysis. riaguard and this driver analyze and alert only. They never place trades, never connect to a broker, and never recommend a security or a transaction. Harborline Supply and Jordan Hale are fictional. No real person, account, or market data is used. Choices about real money belong with the reader and, where appropriate, a qualified adviser.

This repository is private and has no license file.

## What this tool is

riaguard is a market-analysis and alerting library. Its Python reference and its Rust port speak the same JSON contract, `riaguard.cli.v1`, documented in riaguard at `docs/CLI_CONTRACT.md`. One JSON object goes in. One JSON object comes out. The field `engine` is `python` or `rust`.

riaguard-sims does not import riaguard. It starts the CLI you configured, writes the request to stdin, and reads the response from stdout. A config file, an environment variable, or a CLI flag chooses which implementation runs and where it is installed.

Two simulations are built in:

- `business`: a fictional small-business owner looking at a cash sleeve, investment reserves, and an input-cost index.
- `retiree`: a fictional retiree drawing a fixed dollar amount, with sequence risk, drawdown, and regime shifts.

Both use synthetic series from riaguard (`data.synthetic_prices`, and `data.fetch` only with the network disallowed). Seeds and dollar assumptions live in `src/riaguard_sims/specs/`.

## Get started: install the tools

You need Python 3.11 or newer and Rust 1.100.1 (the toolchain riaguard pins). The commit both CLIs must come from is:

`e0bf58eeb3cf6dda26407eb0ea721ce2137772c6`

That is riaguard `main` as of this manual, including the shared CLI and the parity note (67 of 67 ops matching).

### Python CLI

```bash
python -m pip install "riaguard @ git+https://github.com/woodrobuda/riaguard.git@e0bf58eeb3cf6dda26407eb0ea721ce2137772c6"
python -m riaguard --help
```

A one-line check, with the network left off:

```bash
printf '%s\n' '{"op":"data.fetch","args":{"allow_network":false,"ticker":"SYNTH"}}' | python -m riaguard
```

The response has `"ok": true` and `"source": "synthetic (network disabled)"`.

### Rust CLI

```bash
git clone https://github.com/woodrobuda/riaguard.git
git -C riaguard fetch --depth 1 origin e0bf58eeb3cf6dda26407eb0ea721ce2137772c6
git -C riaguard checkout --detach FETCH_HEAD
cargo install --path riaguard/crates/riaguard-cli --locked --root "$HOME/.local"
export PATH="$HOME/.local/bin:$PATH"
riaguard --help
```

`scripts/install_riaguard.sh` does both installs. It needs the network. The test suite does not: tests expect the CLIs to be installed already.

```bash
RIAGUARD_RUST_ROOT="$HOME/.local" bash scripts/install_riaguard.sh
```

### This driver

```bash
python -m pip install -e ".[dev]"
riaguard-sims engines
```

`engines` prints the resolved commands and the pinned commit. It does not call riaguard.

## Get started: choose Python or Rust

Precedence, highest first: CLI flag, then environment variable, then `riaguard-sims.toml`, then the default (`python -m riaguard` and `riaguard` on `PATH`).

Copy `riaguard-sims.toml.example` to `riaguard-sims.toml` if the binaries are not on `PATH`:

```toml
engine = "python"

[python]
command = ["python", "-m", "riaguard"]

[rust]
command = ["riaguard"]
```

Environment variables:

- `RIAGUARD_SIMS_CONFIG` path to the TOML file
- `RIAGUARD_SIMS_ENGINE` `python` or `rust`
- `RIAGUARD_SIMS_PYTHON` command string, or a JSON list such as `["/opt/venv/bin/python","-m","riaguard"]`
- `RIAGUARD_SIMS_RUST` command for the Rust binary

Flags (before or after the subcommand):

```bash
riaguard-sims run business --engine rust --rust-cmd "$HOME/.local/bin/riaguard"
riaguard-sims --engine python --python-cmd "python -m riaguard" run retiree
```

The subprocess always runs with `RIAGUARD_AI` cleared, so the optional model explainer stays off. `POLYGON_API_KEY` is removed from the subprocess environment. No simulation sets `allow_network` to true.

## Run a simulation

```bash
riaguard-sims run business --out output
riaguard-sims run retiree --engine rust --out output
```

Each scenario writes three files:

| File | What it is |
|---|---|
| `output/<scenario>/narrative.md` | Step-by-step reading, in plain language, quoting CLI values |
| `output/<scenario>/transcript.txt` | The same run as a terminal transcript. Long arrays are summarized. |
| `output/<scenario>/result.json` | Every request and the full JSON response, plus highlights |

Backticked tokens such as `` `Sharpe=0.716078073087843` `` are the JSON encoding of a field from that step, so they can be checked against `result.json`.

Checked-in examples from the Python reference are under `examples/output/`.

Regenerate the Word copy of this manual with:

```bash
riaguard-sims manual-docx
```

## Get started: how a small-business owner reads the business output

Read `narrative.md` from the top. The first step should say the fetch stayed on the synthetic fallback. Then three series arrive: cash, reserves, and an input-cost index. Note the dates, the first and last close, and the dollar level the scenario assigned. Those dollars are not a bank balance. They are the notional in `specs/business.json`, scaled by the CLI index.

The quality section is about the bars, not about performance. `ok: true` means the bars were internally consistent. Unexpected sessions are weekday holidays on an approximate exchange calendar. The synthetic generator uses business days, so those holidays show up. That is the calendar, not a bad print.

The metric section is where the sleeves get numbers. `metrics.summary` reports CAGR, volatility, Sharpe, Sortino, Calmar, maxDD, the longest drawdown in bars, hit rate, and a probabilistic Sharpe against zero. maxDD is the deepest peak-to-trough loss of the equity curve built from the returns that were sent. A negative maxDD of about -0.31 is a loss of about 31 percent from a peak, on that synthetic path only.

The Kalman beta is how the log of the reserve index moved with the log of the input-cost index. It is a description of two synthetic series. It is not a hedge to put on. The Kalman slope's sign changes are regime shifts of the filter, not a forecast. Rolling z-scores mark returns that were far from their own recent window.

Alerts fire when the EMA direction changes. Read `from`, `to`, `crossed`, `score`, `threshold`, and the two EMA features. The score is the fast average divided by the slow average, minus one. The threshold on this signal is zero. The alert text includes "No order was placed." The config hash should match `explain.config_hash`. If it does, the alert belongs to that parameter set.

The overlay and the buy-and-hold are hypothetical `engine.run` results with a one-bar delay and a cost model. Compare maxDD, CAGR, exposure, and cost drag. A milder drawdown on one seed is not a reason to change a real reserve. The closing section compares the figures with the planning note in the spec (months of cash outflow, and the drawdown at which this fictional owner wanted to re-read the sleeve). Re-reading is not selling. This program will not turn the comparison into an order.

### Excerpt from the checked-in business run

The reserve sleeve's summary included `maxDD=-0.3149114695805335` (about -31.49%) and `Sharpe=0.716078073087843`. The first EMA alert, on 2022-04-25, recorded `from=0`, `to=1`, `crossed="up"`, `score=0.003307836368319439`, `threshold=0.0`, with `ema_fast=105.61066664616402` and `ema_slow=105.2624756011512`. The alert disclaimer was: "Research alert. Not investment advice. No order was placed."

The closing note on that run said the cash sleeve covered about 8.96 months of the $22,000 outflow in the planning note, against a note of 6 months, and that the reserve drawdown had reached the -15% re-read mark. The hypothetical long-flat overlay's maxDD was about -14.55% against about -31.49% for buy-and-hold, with a CAGR that was not lower on this seed. The narrative says that is not evidence the overlay should be adopted.

## Get started: how a retiree reads the retiree output

The story has two synthetic regimes stitched together, then a fixed withdrawal taken from a starting balance. The withdrawal math is in this driver and is labeled as bookkeeping. The Sharpe, CAGR, and maxDD next to those balances are CLI results on the withdrawal-adjusted returns.

Read the calm series and the stressed series first, including the quality checks. The stitch date is the first stressed bar that remains after the driver removes the price jump. The market summary is before any withdrawal. The next two summaries are the same returns with the withdrawal, once forwards and once reversed.

Sequence risk, on this page, is the gap between those two ending balances. Same returns, same withdrawal, different order. The drawdown paths show whether the worst trough also moved. A planning note of -20% is a prompt to revisit a payout in the story. It is not an instruction to sell.

The Kalman section says what share of bars had a negative slope before and after the stressed regime, and quotes slope alerts. A down-cross means the estimated slope went from non-negative to negative. Many alerts mean the filter flipped often. Use the share of negative slopes, not any one alert, as the regime description. Do not read a flip as a trade.

The vol-targeted holding is a research sizing rule: position shrinks when recent volatility is high, and it never exceeds 1. Compare its maxDD and CAGR with buy-and-hold, then look at the ending balances after the same dollar withdrawal. A milder path on one seed is not a recommendation to target a volatility.

Walk-forward picks an EMA setting on past bars and holds it on the next window. If the folds disagree, the ranking was unstable. `metrics.pbo` is the probability-of-backtest-overfitting figure for the three full-sample rules. A PBO near 1 means the in-sample winner often landed in the worse half out of sample. That is a warning about overfitting on invented data, not a ranking to implement.

`engine.assert_causal` should report `causal: true` for the EMA overlay. That means, on the cuts it tried, past outputs did not change when the future was removed. The wavelet section is different: it sees the whole sample, and the narrative says so.

### Excerpt from the checked-in retiree run

With $800,000 and $36,000 a year, the calendar-order path finished at $354,152.35 and the reversed path finished at $292,486.91. Calendar-order maxDD was `maxDD=-0.6879336982198796` (about -68.79%). The balance did not hit zero. The first slope alert on or after the stressed regime (2020-12-09) was a down-cross on 2020-12-10, `from=1`, `to=-1`, `score=-0.0003537585307882415`, `threshold=0.0`. There were 101 slope alerts in total.

Before withdrawals, buy-and-hold maxDD was about -66.84% and the vol-targeted maxDD was about -24.92%. After the same withdrawal the ending balances were $353,975.30 and $577,360.69. `metrics.pbo` returned `pbo=0.9428571428571428` over `n_combinations=70` combinations. Walk-forward used 5 folds and did not keep a single EMA setting. None of that is a withdrawal plan.

## Workflow: business

Full step list: `docs/workflows/business.md`.

In short: confirm the run is offline, generate the three seeded series, check bar quality, score cash, reserves, and the blend, estimate co-movement and trend, flag unusual reserve returns, record EMA alerts, simulate a long-flat overlay against buy-and-hold with costs, describe the input-cost cycle with a causal filter, and confirm AI is off. Then read the considerations against the planning note. Do not treat them as orders.

## Workflow: retiree

Full step list: `docs/workflows/retiree.md`.

In short: generate a calm regime and a stressed regime, check both, stitch them, score the path with and without a fixed withdrawal and with the returns reversed, describe the slope regime and the z-scores, record slope alerts, compare buy-and-hold with a vol-targeted holding under the same withdrawal, walk-forward a few EMA settings, compute PBO, glance at a whole-sample wavelet split, and check the EMA overlay is causal. Then read the considerations. Do not treat them as a spending policy or a trade.

## Workflow: compare

Full description: `docs/workflows/compare.md`.

```bash
riaguard-sims compare all --out output
```

This runs each scenario on Python, replays every request on Rust, and writes `output/compare/<scenario>.md` plus JSON. A clean report says every step matched within the tolerances from riaguard `docs/PARITY.md`. The `engine` field is ignored at every level. Integers, strings, booleans, and config hashes are exact.

On the checked-in reports, business matched 25 of 25 steps and retiree matched 23 of 23. Differences, if a future riaguard commit introduces any, are listed with the JSON path, the Python value, and the Rust value.

Compare mode does not replace reading the narrative. It only tells you whether the two CLIs agreed.

## Side-by-side rule

`docs/RESPONSE_RULE.md` and `config/response_rule.json` were committed before any of these results, in `19d9d37b3c44bff0382aed079de221f173ea207a`. The rule moves half of the risky sleeve to cash on a down-cross and back on an up-cross, one bar later. The baseline ignores alerts. Helped means the rule ended with more wealth. Hurt means it ended with less. A milder worst drop does not erase a lower ending.

The published run uses seed `20261212` and 1,000 random paths, plus three synthetic stand-ins for 2000–02, 2008–09, and 2022. Those stand-ins are not an S&P tape. See `docs/DATA_SOURCES.md`. Python produced the figures below. Rust produced the same path summaries within the study tolerances (`examples/study/compare.json` records no differences). The older scenario compare, 25 of 25 and 23 of 23, is unchanged.

Open `examples/study/explorer.html`. It is one file, with no network loads and no animation. The path table opens on **Where the rule hurt**. Zoom, pan, a date range, a linear or log wealth scale, and start / middle / end jumps are on the timeline. Factor checkboxes cover alerts, the stress window, drawdown, volatility, cash runway, withdrawals, inflation, and the input-cost index. Hover shows the values. Clicking a hurt path lists each alert's score, threshold, and EMA values.

### Headline results

Business, 1,000 random paths: helped 306 (30.6%), hurt 688 (68.8%), ties 6. Ending gap median -$16,718 (p10 -$51,594, p90 $26,300). Worst drop median -14.40% baseline and -12.15% with the rule. The worst drop was milder on 81.6% of paths, and 510 paths were hurt on ending wealth while still showing a milder drop. That is the cost of sitting in cash through a rebound. No path ran out of money.

Retiree, 1,000 random paths: helped 376 (37.6%), hurt 608 (60.8%), ties 16. Ending gap median -$17,727 (p10 -$114,395, p90 $92,701). Worst drop median -26.62% baseline and -24.33% with the rule. Milder on 74.9% of paths. Ruin rate 0% on both arms. 373 paths were hurt on ending wealth and still had a milder drop.

The three historical stand-ins all finished higher with the rule, and with a milder worst drop, in both scenarios. Business ending gaps were about $83,049 (2000–02), $92,052 (2008–09), and $45,286 (2022). Retiree ending gaps were about $135,381, $176,965, and $82,437. Those three deep declines are not the random-path distribution. The random paths are where the rule usually gave up ending wealth to soften the worst drop.

The full generated note is `examples/study/RESULTS.md`. Static charts are in `examples/study/charts/`.

## Tests

```bash
python -m pytest
```

Unit tests cover bookkeeping, config precedence, the JSON diff, the subprocess client (against a fake CLI, not riaguard), narrative citations, the docx builder, and the repo rules (copyright header, no license file, no import of riaguard).

End-to-end tests, marked `e2e`, run both scenarios on both CLIs and run compare mode. They need the two CLIs on the commands in `RIAGUARD_SIMS_PYTHON` and `RIAGUARD_SIMS_RUST`. They do not use the network. GitHub Actions installs the pinned CLIs first, then runs pytest. See `.github/workflows/ci.yml`.

## Security scan

`scripts/security_scan.sh` runs gitleaks and pip-audit. This repository has no Cargo package, so cargo audit is not part of that script. Findings and the cargo-audit note are in `docs/SECURITY_SCAN.md`.

## What this tool will not do

- It will not place an order, size a real account, or talk to a broker.
- It will not download market data. `data.fetch` is called with `allow_network` false.
- It will not call the optional AI explainer.
- It will not push to the public riaguard repository. That checkout is an install source only.
- It does not ship a license, a release, a package on a public index, or a tag.

## Layout

| Path | Role |
|---|---|
| `src/riaguard_sims/client.py` | JSON stdin/stdout client |
| `src/riaguard_sims/config.py` | File, environment, and flag resolution |
| `src/riaguard_sims/scenarios/` | The two simulations |
| `src/riaguard_sims/specs/` | Fixed seeds, notionals, and planning notes |
| `src/riaguard_sims/tolerances.py` | Parity tolerances used by compare mode |
| `docs/workflows/` | Workflow descriptions |
| `examples/output/` | One Python run of each scenario, and the compare reports |
| `examples/study/explorer.html` | Interactive comparison, one file, no network |
| `config/response_rule.json` | Pre-registered response rule |
| `docs/DATA_SOURCES.md` | Why the stress windows are synthetic stand-ins |
| `scripts/install_riaguard.sh` | Pinned install of both CLIs |
