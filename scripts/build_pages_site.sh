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
cp "${root}/docs/ANALYSIS_REPORT.pdf" "${dest}/ANALYSIS_REPORT.pdf"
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
PY
: > "${dest}/.nojekyll"
echo "pages site: ${dest}"
