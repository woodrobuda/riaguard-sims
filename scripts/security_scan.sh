#!/usr/bin/env bash
# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
# Secret scan and dependency audit for this repository.
# cargo audit is not run here: riaguard-sims has no Cargo.toml.
# The Rust CLI is the pinned external riaguard binary, not a crate of this repo.

set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "${root}"

if ! command -v gitleaks >/dev/null 2>&1; then
  version="${GITLEAKS_VERSION:-8.24.3}"
  archive="/tmp/gitleaks_${version}_linux_x64.tar.gz"
  curl -fsSL -o "${archive}" \
    "https://github.com/gitleaks/gitleaks/releases/download/v${version}/gitleaks_${version}_linux_x64.tar.gz"
  tar -xzf "${archive}" -C /tmp gitleaks
  install_dir="${HOME}/.local/bin"
  mkdir -p "${install_dir}"
  mv /tmp/gitleaks "${install_dir}/gitleaks"
  export PATH="${install_dir}:${PATH}"
fi

echo "== gitleaks $(gitleaks version) =="
# Files on disk, and git history when this directory is a clone.
gitleaks detect --source . --no-git --redact --no-banner --exit-code 1
if [[ -d .git ]]; then
  gitleaks detect --source . --redact --no-banner --exit-code 1
fi

echo "== pip-audit =="
# Ubuntu's pip 24.0 has published advisories. Upgrade it before auditing.
python -m pip install --upgrade "pip>=26.2" >/dev/null
python -m pip install -e ".[dev]" >/dev/null
python -m pip install pip-audit >/dev/null
python -m pip_audit --progress-spinner off
