# riaguard-sims

Copyright 2026 Roy Woods

Synthetic-data simulations that drive [riaguard](https://github.com/woodrobuda/riaguard) through the shared JSON CLI (`riaguard.cli.v1`). The driver never imports riaguard. A config file, an environment variable, or a CLI flag selects the Python reference or the Rust port and the command that runs each one.

This repository is private. It does not include a license file. riaguard itself stays read-only from here: nothing in this repo pushes to it.

**Not financial advice.** The simulations analyze and alert only. They never place trades, never connect to a broker, and never recommend a security or a transaction. Harborline Supply and Jordan Hale are fictional. Every price series is synthetic.

## Run

```bash
python -m riaguard_sims run business --engine python --out output
python -m riaguard_sims run retiree --engine rust --out output
python -m riaguard_sims compare all --out output
```

Each run writes `narrative.md`, `transcript.txt`, and `result.json`. Compare mode writes a Markdown report and a JSON difference list. Install and configuration are in [docs/USER_MANUAL.md](docs/USER_MANUAL.md). The same manual is generated as [docs/USER_MANUAL.docx](docs/USER_MANUAL.docx).

Checked-in example output from the Python reference, plus the Python-versus-Rust compare reports, is under `examples/output/`.

## Layout

| Path | What it is |
|---|---|
| `src/riaguard_sims/` | Driver, compare mode, and the two scenarios |
| `src/riaguard_sims/specs/` | Fixed synthetic parameters (seeds, notionals, withdrawals) |
| `docs/workflows/` | Step-by-step workflow for each simulation and for compare mode |
| `scripts/install_riaguard.sh` | Install both CLIs from the pinned riaguard commit |
| `.github/workflows/ci.yml` | Tests and security scans |

The pinned commit is `e0bf58eeb3cf6dda26407eb0ea721ce2137772c6` on `woodrobuda/riaguard` `main`.
