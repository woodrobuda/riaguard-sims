# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Run both validation examples and write the presentation artifacts."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from riaguard_sims.client import EngineClient
from riaguard_sims.pin import RIAGUARD_COMMIT
from riaguard_sims.validation.charts import write_all_charts
from riaguard_sims.validation.example_a import run_example_a
from riaguard_sims.validation.example_b import run_example_b
from riaguard_sims.validation.report import DISCLAIMER, write_reports


def run_validation(client: EngineClient, out_dir: Path, report_dir: Path | None = None) -> dict:
    print("validation example A", flush=True)
    example_a = run_example_a(client)
    print("validation example B", flush=True)
    example_b = run_example_b(client)
    results = {
        "disclaimer": DISCLAIMER,
        "copyright": "Copyright 2026 Roy Woods",
        "riaguard_commit": RIAGUARD_COMMIT,
        "engine": client.name,
        "example_a": example_a,
        "example_b": example_b,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    results_path = out_dir / "results.json"
    results_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    chart_dir = out_dir / "charts"
    written_charts = write_all_charts(results, chart_dir)
    docs_dir = report_dir
    if docs_dir is not None:
        docs_charts = docs_dir / "validation_charts"
        docs_charts.mkdir(parents=True, exist_ok=True)
        for path in written_charts:
            if path.suffix == ".png":
                shutil.copy2(path, docs_charts / path.name)
        write_reports(results, out_dir, docs_dir)
    else:
        write_reports(results, out_dir, out_dir)
    return results
