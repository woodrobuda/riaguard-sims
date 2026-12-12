# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Repo rules: Apache-2.0 headers, no secrets, no riaguard import."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "riaguard_sims"
_IMPORT = re.compile(r"^\s*(?:import|from)\s+riaguard\b", re.M)


def test_apache_license_and_notice():
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in license_text
    assert "Version 2.0, January 2004" in license_text
    notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
    assert notice.startswith("riaguard-sims\nCopyright 2026 Roy Woods")


def test_readme_is_a_simulation_notice():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Copyright 2026 Roy Woods" in readme
    assert "Simulation only. Not financial advice." in readme
    assert "it never places trades" in readme
    assert "docs/BRING_YOUR_OWN_DATA.md" in readme
    assert "docs/ANALYSIS_REPORT.md" in readme


def test_source_headers():
    files = list(SRC.rglob("*.py"))
    assert files
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert text.startswith("# Copyright 2026 Roy Woods\n# SPDX-License-Identifier: Apache-2.0\n"), path
        assert _IMPORT.search(text) is None
        assert "allow_network\": true" not in text
        assert "allow_network=True" not in text


def test_no_secret_material_in_project_files():
    banned = (
        "BEGIN " + "PRIVATE KEY",
        "BEGIN " + "RSA PRIVATE KEY",
        "AK" + "IA",
        "gh" + "p_",
        "xo" + "xb-",
        "POLYGON_" + "API_KEY=",
    )
    roots = [SRC, ROOT / "docs", ROOT / "scripts", ROOT / ".github"]
    files = [ROOT / "README.md", ROOT / "pyproject.toml", ROOT / "riaguard-sims.toml.example"]
    for root in roots:
        if root.exists():
            files.extend(path for path in root.rglob("*") if path.is_file())
    for path in files:
        if path.suffix in {".png", ".docx", ".zip", ".pdf", ".svg"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for token in banned:
            assert token not in text, f"{token} in {path}"
