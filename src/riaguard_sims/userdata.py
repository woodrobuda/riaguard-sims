# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Load a price file the user licenses themselves.

The bundled study does not call this. A spec that sets ``price_csv`` does,
from ``riaguard_sims.study.load_market``.
"""

from __future__ import annotations

import csv
from pathlib import Path


def load_price_csv(path: str | Path) -> dict:
    """Read one price path from a CSV.

    Required columns are ``date`` and ``close``. ``date`` is ``YYYY-MM-DD``.
    ``close`` is the bar's level, not a return. Rows must be oldest first,
    with no duplicate dates. An optional ``symbol`` column is ignored.
    Each row becomes one bar. This function does not fill gaps and does not
    download anything.
    """
    file_path = Path(path)
    with file_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{file_path} has no header")
        fields = [name.strip() for name in reader.fieldnames]
        if "date" not in fields or "close" not in fields:
            raise ValueError(f"{file_path} must have date and close columns, got {fields}")
        dates: list[str] = []
        closes: list[float] = []
        for line_no, row in enumerate(reader, start=2):
            raw_date = (row.get("date") or "").strip()
            raw_close = (row.get("close") or "").strip()
            if len(raw_date) != 10 or raw_date[4] != "-" or raw_date[7] != "-":
                raise ValueError(f"{file_path}:{line_no} date must be YYYY-MM-DD, got {raw_date!r}")
            try:
                close = float(raw_close)
            except ValueError as exc:
                raise ValueError(f"{file_path}:{line_no} close is not a number") from exc
            if close != close or close in (float("inf"), float("-inf")):
                raise ValueError(f"{file_path}:{line_no} close is not finite")
            dates.append(raw_date)
            closes.append(close)
    if len(closes) < 2:
        raise ValueError(f"{file_path} needs at least two bars")
    for earlier, later in zip(dates, dates[1:]):
        if later <= earlier:
            raise ValueError(f"{file_path} dates must be strictly increasing, got {earlier} then {later}")
    return {
        "index": [f"{day}T00:00:00+00:00" for day in dates],
        "close": closes,
        "source": str(file_path),
    }


def user_price_spec(path: str | Path, scenario: str, spec_id: str = "user-csv") -> dict:
    """Build the spec ``load_market`` reads when the risky series is a user file."""
    if scenario not in ("business", "retiree"):
        raise ValueError("scenario must be business or retiree")
    return {
        "id": spec_id,
        "kind": "historical",
        "name": spec_id,
        "scenario": scenario,
        "regime": "user",
        "price_csv": str(path),
        "close": None,
        "input_params": None,
        "series_label": "user file",
    }
