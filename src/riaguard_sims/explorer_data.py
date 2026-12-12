# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Filter and sort study rows. The HTML explorer uses the same labels."""

from __future__ import annotations


MODES = ("hurt", "helped", "ruin", "worse_drawdown", "historical", "random", "all")


def filter_rows(summaries: list[dict], mode: str) -> list[dict]:
    if mode == "hurt":
        return [row for row in summaries if row["hurt"]]
    if mode == "helped":
        return [row for row in summaries if row["helped"]]
    if mode == "ruin":
        return [row for row in summaries if row["ruin_base"] or row["ruin_rule"]]
    if mode == "worse_drawdown":
        return [row for row in summaries if row["worse_drawdown"]]
    if mode == "historical":
        return [row for row in summaries if row["kind"] == "historical"]
    if mode == "random":
        return [row for row in summaries if row["kind"] == "random"]
    if mode == "all":
        return list(summaries)
    raise KeyError(mode)


def sort_rows(rows: list[dict], key: str, descending: bool = False) -> list[dict]:
    if key not in {
        "ending_gap", "maxdd_gap", "ending_base", "ending_rule",
        "maxdd_base", "maxdd_rule", "alert_count", "id",
    }:
        raise KeyError(key)
    return sorted(rows, key=lambda row: (row[key] is None, row[key]), reverse=descending)


def missing_failure_timelines(summaries: list[dict], timeline_ids: set[str]) -> list[str]:
    """Hurt paths, ruin paths, and historical windows must all be stored in full."""
    missing = []
    for row in summaries:
        needed = row["hurt"] or row["ruin_base"] or row["ruin_rule"] or row["kind"] == "historical"
        if needed and row["id"] not in timeline_ids:
            missing.append(row["id"])
    return missing
