# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Synthetic stand-ins for three published equity stress windows.

The daily S&P 500 tape is copyrighted and is not included. These paths are built
so the peak-to-trough log change matches a published percent decline, over the
weekdays from the published peak date to the published trough date.
"""

from __future__ import annotations

import math
import random
from datetime import date, timedelta

# Published peak-to-trough declines and dates. Percents and dates only.
# Sources are named in docs/DATA_SOURCES.md. Index levels are not stored.
STRESS_WINDOWS = (
    {
        "id": "h-2000",
        "name": "2000-2002",
        "peak": "2000-03-24",
        "trough": "2002-10-09",
        "drawdown": -0.491,
        "noise_sigma": 0.22,
        "seed": 20000324,
    },
    {
        "id": "h-2008",
        "name": "2008-2009",
        "peak": "2007-10-09",
        "trough": "2009-03-09",
        "drawdown": -0.568,
        "noise_sigma": 0.40,
        "seed": 20071009,
    },
    {
        "id": "h-2022",
        "name": "2022",
        "peak": "2022-01-03",
        "trough": "2022-10-12",
        "drawdown": -0.254,
        "noise_sigma": 0.24,
        "seed": 20220103,
    },
)

WARMUP_BARS = 80
RECOVERY_BARS = 126
RETRACE = 0.5


def _parse(day: str) -> date:
    return date.fromisoformat(day)


def weekdays_between(start: date, end: date) -> list[date]:
    """Weekdays from start through end, inclusive."""
    out = []
    day = start
    while day <= end:
        if day.weekday() < 5:
            out.append(day)
        day += timedelta(days=1)
    return out


def add_weekdays(origin: date, bars: int, *, forward: bool) -> date:
    """Step `bars` weekdays forward or back. The origin itself is not counted."""
    day = origin
    left = bars
    step = 1 if forward else -1
    while left:
        day += timedelta(days=step)
        if day.weekday() < 5:
            left -= 1
    return day


def _rescale(values: list[float], target_sum: float) -> list[float]:
    total = sum(values)
    if total == 0.0:
        raise ValueError("cannot rescale a zero-sum return segment")
    scale = target_sum / total
    return [value * scale for value in values]


def _normals(rng: random.Random, n: int, sigma_annual: float) -> list[float]:
    daily = sigma_annual / math.sqrt(252.0)
    return [rng.gauss(0.0, daily) for _ in range(n)]


def build_stress_path(spec: dict) -> dict:
    """Warm up flat, decline to the published drawdown, then retrace half of that log drop."""
    peak = _parse(spec["peak"])
    trough = _parse(spec["trough"])
    # The peak date is the last flat bar. The decline starts the next weekday
    # and ends on the trough date, so the peak-to-trough ratio uses every
    # decline return and none of the warmup.
    decline_days = [day for day in weekdays_between(peak + timedelta(days=1), trough) if day > peak]
    if len(decline_days) < 2:
        raise ValueError(f"{spec['id']} decline is too short")
    warmup_start = add_weekdays(peak, WARMUP_BARS, forward=False)
    warmup_days = [day for day in weekdays_between(warmup_start, peak - timedelta(days=1)) if day < peak]
    warmup_days = warmup_days[-WARMUP_BARS:]
    recovery_end = add_weekdays(trough, RECOVERY_BARS, forward=True)
    recovery_days = [day for day in weekdays_between(trough + timedelta(days=1), recovery_end) if day > trough]
    recovery_days = recovery_days[:RECOVERY_BARS]
    if len(warmup_days) != WARMUP_BARS or len(recovery_days) != RECOVERY_BARS:
        raise ValueError(
            f"{spec['id']} calendar bars warmup={len(warmup_days)} recovery={len(recovery_days)}"
        )
    dates = warmup_days + [peak] + decline_days + recovery_days
    rng = random.Random(spec["seed"])
    target = math.log(1.0 + spec["drawdown"])
    decline = _rescale(
        [target / len(decline_days) + z for z in _normals(rng, len(decline_days), spec["noise_sigma"])],
        target,
    )
    recovery_target = -RETRACE * target
    recovery = _rescale(
        [recovery_target / len(recovery_days) + z for z in _normals(rng, len(recovery_days), spec["noise_sigma"])],
        recovery_target,
    )
    log_returns = [0.0] * len(warmup_days) + [0.0] + decline + recovery
    if len(log_returns) != len(dates):
        raise ValueError("date and return lengths differ")
    closes = []
    level = 100.0
    for i, log_r in enumerate(log_returns):
        if i:
            level *= math.exp(log_r)
        closes.append(level)
    peak_i = len(warmup_days)
    trough_i = peak_i + len(decline_days)
    realized = closes[trough_i] / closes[peak_i] - 1.0
    simple = [0.0]
    simple.extend(closes[i] / closes[i - 1] - 1.0 for i in range(1, len(closes)))
    # Realized vol of the decline segment, annualized, for the data note.
    segment = simple[peak_i: trough_i + 1]
    mean = sum(segment) / len(segment)
    var = sum((x - mean) ** 2 for x in segment) / max(len(segment) - 1, 1)
    realized_vol = math.sqrt(var) * math.sqrt(252.0)
    index = [f"{day.isoformat()}T00:00:00+00:00" for day in dates]
    return {
        "id": spec["id"],
        "name": spec["name"],
        "peak": spec["peak"],
        "trough": spec["trough"],
        "target_drawdown": spec["drawdown"],
        "realized_peak_to_trough": realized,
        "realized_decline_vol": realized_vol,
        "noise_sigma": spec["noise_sigma"],
        "seed": spec["seed"],
        "peak_bar": peak_i,
        "trough_bar": trough_i,
        "index": index,
        "close": closes,
        "warmup_bars": WARMUP_BARS,
        "recovery_bars": RECOVERY_BARS,
        "retrace": RETRACE,
    }


def all_stress_paths() -> list[dict]:
    return [build_stress_path(spec) for spec in STRESS_WINDOWS]
