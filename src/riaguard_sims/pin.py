# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""The riaguard revision CI installs. Tests themselves do not clone or download it."""

RIAGUARD_GIT_URL = "https://github.com/woodrobuda/riaguard.git"
# main at the time this driver was written, which includes the Python reference,
# the Rust port, and docs/CLI_CONTRACT.md.
RIAGUARD_COMMIT = "e0bf58eeb3cf6dda26407eb0ea721ce2137772c6"
