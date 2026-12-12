# Copyright 2026 Roy Woods
"""Repo rules: private copyright headers, no license file, no secrets, no riaguard import."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "riaguard_sims"
_IMPORT = re.compile(r"^\s*(?:import|from)\s+riaguard\b", re.M)


def test_no_license_file():
    assert not (ROOT / "LICENSE").exists()
    assert not (ROOT / "LICENSE.md").exists()
    assert not (ROOT / "COPYING").exists()


def test_readme_copyright():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Copyright 2026 Roy Woods" in readme
    assert "SPDX" not in readme


def test_source_headers_and_no_spdx():
    files = list(SRC.rglob("*.py"))
    assert files
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert text.startswith("# Copyright 2026 Roy Woods"), path
        assert "SPDX" not in text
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
