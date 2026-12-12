# Copyright 2026 Roy Woods

# Compare workflow

Compare mode runs a scenario on the Python reference, keeps every JSON request, sends those same requests to the Rust CLI, and diffs the responses.

```bash
riaguard-sims compare business
riaguard-sims compare retiree
riaguard-sims compare all
```

Python is the reference, as in riaguard's own parity note. The Rust command is whatever `[rust].command` or `RIAGUARD_SIMS_RUST` or `--rust-cmd` resolves to. Compare ignores the selected `--engine` flag: it always runs both.

## What is compared

The whole response envelope is compared, except any field named `engine`. `docs/CLI_CONTRACT.md` in riaguard says that field is the only one allowed to differ when a result matches. `ai.status` puts `engine` inside `result` as well as on the envelope. Both are ignored. Versions, config hashes, strings, booleans, and integers are exact.

Floats use the absolute and relative tolerances in riaguard `docs/PARITY.md`, copied in `src/riaguard_sims/tolerances.py`. Examples: metrics and the EMA path use about `1e-8`, and Kalman, wavelets, Welch, walk-forward, and PBO use `1e-6`.

A step matches only when both CLIs returned `ok: true` and the diff is empty. The process exit code is in the client error if a CLI crashes or returns non-JSON.

## Output

- `output/<scenario>/` is the Python reference narrative, transcript, and full JSON.
- `output/compare/<scenario>.md` is a step list with match or differ.
- `output/compare/<scenario>.json` is the same report, including paths and values when a step differs. At most 25 differences are stored per step.

The checked-in reports are `examples/output/compare/business.md` and `examples/output/compare/retiree.md`.

The compare does not open a network socket. It replays requests the Python run already produced, and those requests use synthetic ops only.
