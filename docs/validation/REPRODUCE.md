# Reproduce the validation examples

Copyright 2026 Roy Woods

**Analysis, not financial advice.**

Install the pinned riaguard CLIs with `scripts/install_riaguard.sh`, then:

```bash
python -m pip install -e ".[dev]"
python -m riaguard_sims validate --engine python --out examples/validation --report docs
```

That command:

1. Loads the archived PR #5 summary statistics from `src/riaguard_sims/specs/pr5_archive.json`.
2. Builds the locked synthetic paths through `data.synthetic_prices`.
3. Scores Example A and Example B through the riaguard JSON CLI.
4. Writes `examples/validation/results.json`, charts, walkthroughs, and `examples/validation/explorer.html`.
5. Writes `docs/VALIDATION_REPORT.md`, `.docx`, and `.pdf`, plus `docs/validation_charts/`.

The explorer is one file. It does not load a script or a font from the network.

Empirical source: `woodrobuda/riaguard` PR #5, merge commit `db8fb80423721a254209bb37a2d4084f6632ef43`, files `docs/research/2026-12-25-four-strategy-calmar-report.md` and `docs/research/2026-12-25-four-strategy-calmar-results.json`.
