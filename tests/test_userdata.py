# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""A user CSV replaces synthetic prices through the documented loader."""

from pathlib import Path

import pytest

from riaguard_sims.study import load_market
from riaguard_sims.userdata import load_price_csv, user_price_spec

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "userdata" / "tiny_prices.csv"


class _RefuseClient:
    def map_calls(self, jobs, workers):
        raise AssertionError(f"user CSV must not call the CLI, got {jobs}")


def test_example_csv_matches_the_documented_columns():
    frame = load_price_csv(EXAMPLE)
    assert frame["close"] == [100.0, 101.5, 99.25, 100.1]
    assert frame["index"][0] == "2016-01-04T00:00:00+00:00"
    assert frame["index"][-1].startswith("2016-01-07")


def test_load_market_uses_the_user_csv_and_skips_the_cli():
    spec = user_price_spec(EXAMPLE, "business", spec_id="tiny")
    rows = load_market(_RefuseClient(), [spec], workers=1)
    assert rows[0]["close"] == [100.0, 101.5, 99.25, 100.1]
    assert rows[0]["series_label"] == "user file"
    assert rows[0]["input_close"] is None


def test_pages_site_is_the_explorer_and_the_pdf_without_network_urls(tmp_path):
    import subprocess
    script = ROOT / "scripts" / "build_pages_site.sh"
    subprocess.check_call(["bash", str(script), str(tmp_path)])
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "https://" not in page
    assert "http://" not in page
    assert 'href="ANALYSIS_REPORT.pdf"' in page
    assert (tmp_path / "ANALYSIS_REPORT.pdf").is_file()
    assert (tmp_path / ".nojekyll").is_file()


def test_unsorted_or_short_csv_is_rejected(tmp_path):
    short = tmp_path / "short.csv"
    short.write_text("date,close\n2020-01-02,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="at least two"):
        load_price_csv(short)
    backwards = tmp_path / "backwards.csv"
    backwards.write_text("date,close\n2020-01-03,2\n2020-01-02,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="strictly increasing"):
        load_price_csv(backwards)
