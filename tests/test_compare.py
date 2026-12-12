# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""JSON comparison within the tolerances documented by riaguard."""

from riaguard_sims.compare import diff_values


def test_engine_field_is_ignored_at_every_level():
    left = {"ok": True, "engine": "python", "result": {"enabled": False, "engine": "python", "value": 1.0}}
    right = {"ok": True, "engine": "rust", "result": {"enabled": False, "engine": "rust", "value": 1.0}}
    assert diff_values(left, right, "ai.status") == []


def test_float_within_and_outside_tolerance():
    op = "metrics.sharpe"
    close = diff_values({"value": 1.0}, {"value": 1.0 + 1e-10}, op)
    assert close == []
    far = diff_values({"value": 1.0}, {"value": 1.01}, op)
    assert far and far[0]["kind"] == "float"
    assert far[0]["path"] == "$.value"


def test_integers_and_strings_are_exact():
    assert diff_values({"n": 3, "name": "ema"}, {"n": 3, "name": "ema"}, "explain.alerts") == []
    mismatch = diff_values({"n": 3}, {"n": 4}, "metrics.max_drawdown_duration")
    assert mismatch[0]["kind"] == "value"


def test_int_and_float_are_not_silently_equal():
    diffs = diff_values({"n": 3}, {"n": 3.0}, "metrics.summary")
    assert diffs[0]["kind"] == "type"


def test_length_mismatch():
    diffs = diff_values({"values": [1.0, 2.0]}, {"values": [1.0]}, "streaming.ema")
    assert diffs[0]["kind"] == "length"
