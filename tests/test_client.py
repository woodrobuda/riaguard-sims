# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Client behavior against a fake CLI, so the test does not import riaguard."""

import json
import sys
from pathlib import Path

import pytest

from riaguard_sims.client import EngineClient, EngineError

FAKE = [sys.executable, str(Path(__file__).with_name("fake_cli.py"))]


def test_round_trip_quotes_the_request_result():
    client = EngineClient("python", FAKE)
    body = client.call("metrics.sharpe", {"returns": [0.25, -0.05]})
    assert body["ok"] is True
    assert body["result"]["value"] == pytest.approx(0.20)
    assert body["contract"] == "riaguard.cli.v1"


def test_failed_op_raises():
    client = EngineClient("python", FAKE)
    with pytest.raises(EngineError, match="forced failure"):
        client.call("fail", {})


def test_check_false_returns_the_error_envelope():
    client = EngineClient("rust", FAKE)
    body = client.call("fail", {}, check=False)
    assert body["ok"] is False
    assert body["error"]["type"] == "value_error"


def test_missing_binary():
    client = EngineClient("python", ["riaguard-sims-missing-binary"])
    with pytest.raises(EngineError, match="could not start"):
        client.call("metrics.sharpe", {"returns": [0.0]})


def test_client_source_does_not_import_riaguard():
    source = Path(__file__).resolve().parents[1].joinpath("src/riaguard_sims/client.py").read_text(encoding="utf-8")
    assert "import riaguard\n" not in source
    assert "from riaguard" not in source
    assert json.dumps({"contract": "riaguard.cli.v1"})
