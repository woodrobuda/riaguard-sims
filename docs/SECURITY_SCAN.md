# Security scan

Copyright 2026 Roy Woods

Scan date: 2026-12-12. Re-ran after the multi-rule holdout, the analysis report, and the explorer were added.

The filesystem scan covered the working tree, including `examples/study/explorer.html`, the analysis report, and the chart files (about 17 MB). A git-history scan after commit `2eba87c` covered 12 commits and about 41 MB. Both reported no leaks. pip-audit, after upgrading pip to at least 26.2, reported no known vulnerabilities. `cargo-audit` 0.23.0 on the pinned riaguard lockfile (`/tmp/riaguard`, 204 crates) exited 0 with no vulnerabilities.

This repository has no runtime third-party Python dependencies and no Cargo package. The Rust CLI it shells out to is the pinned riaguard binary (`e0bf58eeb3cf6dda26407eb0ea721ce2137772c6`), installed from GitHub. It is not vendored here.

`scripts/security_scan.sh` is what CI runs. It upgrades pip, installs this project with the dev extra (pytest), runs gitleaks, and runs pip-audit.

## gitleaks 8.24.3

Commands:

```bash
gitleaks detect --source . --no-git --redact --no-banner --exit-code 1
gitleaks detect --source . --redact --no-banner --exit-code 1
```

The filesystem scan covered the working tree, including the holdout explorer HTML, the analysis report, and the chart files (about 17 MB). A git-history scan after commit `2eba87c` covered 12 commits and about 41 MB. Both reported no leaks.

There are no API keys, tokens, private keys, or real account identifiers in the tree. Scenario dollars and seeds are fictional parameters.

## pip-audit 2.10.1

The Ubuntu virtualenv started with pip 24.0. Auditing that environment reported 12 advisories, all against pip itself, not against pytest or against riaguard's libraries:

| ID | Fix |
|---|---|
| PYSEC-2026-1795 | 25.3 |
| PYSEC-2026-1796 | 26.0 |
| PYSEC-2026-2875 | 26.1 |
| PYSEC-2026-2876 | 26.1 |
| PYSEC-2026-196 | 26.1.2 |
| PYSEC-2026-3721 | 26.2 |

`scripts/security_scan.sh` upgrades pip to `>=26.2` before the audit. After that upgrade, `pip-audit` reported no known vulnerabilities.

A second audit of an environment that also had the pinned riaguard install (numpy, pandas, scipy, PyWavelets, matplotlib, and their dependencies) also reported no known vulnerabilities after the same pip upgrade. pip-audit skipped the names `riaguard` and `riaguard-sims` because those distributions are not on PyPI. Their third-party dependencies, which are on PyPI, were audited with the rest of the environment and were not listed.

```text
No known vulnerabilities found
Name          Skip Reason
------------- ----------------------------------------------------------------------------
riaguard-sims Dependency not found on PyPI and could not be audited: riaguard-sims (0.1.0)
```

## cargo audit

riaguard-sims has no `Cargo.toml` and no `Cargo.lock`, so there is nothing in this repository for cargo audit to scan. The Rust CLI is built from the pinned riaguard checkout with `cargo install --locked`.

On 2026-12-12, `cargo-audit` 0.23.0 was run in that checkout (`/tmp/cargo-audit-new/bin/cargo-audit audit`), which loads riaguard's `.cargo/audit.toml`:

```text
Fetching advisory database from `https://github.com/RustSec/advisory-db.git`
Loaded 1641 security advisories
Scanning Cargo.lock for vulnerabilities (204 crate dependencies)
```

Exit code 0. The JSON report has `vulnerabilities.found` false and `vulnerabilities.count` 0.

That config ignores two unmaintained advisories that have no patched release. They are not vulnerabilities. They are upstream ignores, not ignores added by this repository:

| Crate | Advisory | Why riaguard ignores it |
|---|---|---|
| chrono 0.4 | RUSTSEC-2026-0543 | Unmaintained, no patched release. Used for calendars and timestamps, not for certificate times. |
| paste 1.0 | RUSTSEC-2024-0436 | Unmaintained transitive macro dependency. No vulnerability assigned. |

`cargo-audit` 0.21.2 cannot read the current advisory database (it rejects CVSS 4.0 records), so 0.23.0 is the version that produced the result above. It was built with Rust 1.100.1, the same toolchain riaguard pins. CI for this repository does not run cargo audit, because this repository has no lockfile. It does run gitleaks and pip-audit.
