#!/usr/bin/env bash
# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
# Install the pinned riaguard Python package and Rust CLI.
# This script uses the network. The test suite does not.

set -euo pipefail

COMMIT="e0bf58eeb3cf6dda26407eb0ea721ce2137772c6"
URL="https://github.com/woodrobuda/riaguard.git"
ROOT="${RIAGUARD_RUST_ROOT:-${HOME}/.local}"
SRC="${RIAGUARD_SRC:-$(mktemp -d)}"

python -m pip install "riaguard @ git+${URL}@${COMMIT}"

if [[ ! -d "${SRC}/.git" ]]; then
  git init "${SRC}"
  git -C "${SRC}" remote add origin "${URL}"
fi
git -C "${SRC}" fetch --depth 1 origin "${COMMIT}"
git -C "${SRC}" checkout --detach FETCH_HEAD
cargo install --path "${SRC}/crates/riaguard-cli" --locked --root "${ROOT}"
echo "Python CLI: python -m riaguard"
echo "Rust CLI: ${ROOT}/bin/riaguard"
echo "Pinned commit: ${COMMIT}"
