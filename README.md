# riaguard-sims

Copyright 2026 Roy Woods

**Simulation only. Not financial advice. Analysis only; it never places trades.**

This project drives [riaguard](https://github.com/woodrobuda/riaguard) through its JSON command-line contract. It does not import riaguard, it does not connect to a broker, and it does not recommend a security or a transaction. Harborline Supply and Jordan Hale are fictional. The prices in this repository are synthetic.

## What it does

riaguard reads a price path and emits alerts when a short moving average crosses a long one. This repository asks a simple question: if a fictional portfolio had followed a response rule that was written down in advance, would it have ended with more money than ignoring the alerts?

There are two stories.

- **Harborline Supply**, a fictional small business, starts with $600,000, 70% of it in a risky sleeve, and a $22,000 monthly outflow used only to measure cash runway.
- **Jordan Hale**, a fictional retiree, starts with $800,000, fully invested, and withdraws $36,000 a year.

Each story is run twice on the same prices. One arm ignores the alerts. The other follows a pre-registered rule: move some of the risky sleeve to cash after a down-cross, and move it back after an up-cross. A run is 504 weekday bars, about two years. The headline sample is 1,000 holdout paths that were not used to choose the rule settings. Four other rules (stepping down gradually, scaling with recent volatility, returning on a timer or a faster signal, and acting only when the alert score is large) were frozen before that sample was scored.

## What the holdout showed

The figures below are copied from the generated report, not retyped as a new study. Ending gap is the rule's ending wealth minus the baseline's. A negative number means following the rule finished with less.

On a typical path (the median), no rule beat ignoring the alerts. The reference rule's median gap was about -$18,017 for the business and about -$21,827 for the retiree. The other rules were less negative, or $0 when the rule usually did not trade. None had a positive median.

The worst 10% of paths (the 10th percentile of the ending gap) lost more. For the reference rule that was about -$56,414 for the business and about -$105,705 for the retiree. The severity gate's business p10 was about -$72,666 even though its median was $0, because the times it did trade could cost a lot.

Every rule softened the typical worst drop relative to ignoring the alerts. A milder drop did not pay the portfolio back: hundreds of paths lost ending wealth and still had a milder drop.

The 2000–02, 2008–09, and 2022 windows are **synthetic stand-ins**, shaped to published peak dates, trough dates, and decline percentages. They are not a market tape. Ken French, Robert Shiller, and FRED's S&P 500 series were checked and not copied in, because their terms do not clearly allow that. See [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).

The full write-up is [docs/ANALYSIS_REPORT.md](docs/ANALYSIS_REPORT.md) ([PDF](docs/ANALYSIS_REPORT.pdf)). The one-file explorer is [examples/study/explorer.html](examples/study/explorer.html). It opens on the paths where the selected rule hurt, and it does not load a script or a font from the network. To score your own licensed prices, read [docs/BRING_YOUR_OWN_DATA.md](docs/BRING_YOUR_OWN_DATA.md).

## Validation examples

Two presentation examples show how riaguard's cost-aware, anti-overfitting audit catches strategies that fail after realistic costs or after a disjoint holdout.

- **Example A** is the cost-drag reality check: high-turnover sleeves that look fine at 0× and fail at 1×, contrasted with a low-turnover SMA overlay whose smaller drawdown comes from cash.
- **Example B** is the Calmar-versus-Sharpe walk-forward audit, with PBO, DSR, and a pre-deployment checklist.

Empirical 2010–2026 figures are cited from riaguard PR #5. The live runs use seeded synthetic paths so the examples stay reproducible offline. The write-up is [docs/VALIDATION_REPORT.md](docs/VALIDATION_REPORT.md) ([PDF](docs/VALIDATION_REPORT.pdf)). The explorer is [examples/validation/explorer.html](examples/validation/explorer.html). The advisor workflow is [docs/validation/WORKFLOW.md](docs/validation/WORKFLOW.md). Reproduce with [docs/validation/REPRODUCE.md](docs/validation/REPRODUCE.md).

**Analysis, not financial advice.**

## Run

Install the pinned riaguard command-line tools with `scripts/install_riaguard.sh`, then:

```bash
python -m riaguard_sims run business --engine python --out output
python -m riaguard_sims run retiree --engine rust --out output
python -m riaguard_sims holdout --compare --out examples/study
python -m riaguard_sims validate --engine python --out examples/validation --report docs
```

`run` writes a narrative of the fictional synthetic scenario. `holdout` scores the frozen rules on the held-out synthetic paths. Install notes are in [docs/USER_MANUAL.md](docs/USER_MANUAL.md).

The pinned riaguard commit is `e0bf58eeb3cf6dda26407eb0ea721ce2137772c6`.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
