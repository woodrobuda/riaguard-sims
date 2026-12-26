#!/usr/bin/env bash
# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
# Assemble the GitHub Pages site from files already in the repo.
# No network, no trackers, no third-party script.

set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
dest="${1:-${root}/site}"
mkdir -p "${dest}"
cp "${root}/examples/study/explorer.html" "${dest}/index.html"
cp "${root}/examples/validation/explorer.html" "${dest}/validation.html"
cp "${root}/docs/ANALYSIS_REPORT.pdf" "${dest}/ANALYSIS_REPORT.pdf"
cp "${root}/docs/VALIDATION_REPORT.pdf" "${dest}/VALIDATION_REPORT.pdf"
python3 - "${dest}/index.html" <<'PY'
import pathlib, sys
path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = 'href="../../docs/ANALYSIS_REPORT.md">docs/ANALYSIS_REPORT.md'
new = 'href="ANALYSIS_REPORT.pdf">ANALYSIS_REPORT.pdf'
if old not in text:
    raise SystemExit("explorer link to the analysis report was not found")
text = text.replace(old, new, 1)
if "http://" in text or "https://" in text:
    raise SystemExit("the published page contains a network URL")
path.write_text(text, encoding="utf-8")
validation = pathlib.Path(sys.argv[1]).with_name("validation.html")
validation_text = validation.read_text(encoding="utf-8")
if "http://" in validation_text or "https://" in validation_text:
    raise SystemExit("the validation page contains a network URL")
PY
: > "${dest}/.nojekyll"
echo "pages site: ${dest}"
