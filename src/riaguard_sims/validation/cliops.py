# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Thin wrappers around the riaguard JSON CLI. This module does not import riaguard."""

from __future__ import annotations

from riaguard_sims.client import EngineClient


def call(client: EngineClient, op: str, args: dict | None = None) -> dict:
    return client.call(op, args or {})["result"]


def synthetic_prices(client: EngineClient, spec: dict) -> dict:
    return call(client, "data.synthetic_prices", spec)


def sma(client: EngineClient, values: list[float], n: int) -> list:
    return call(client, "streaming.sma", {"values": values, "n": n})["values"]


def signal(client: EngineClient, name: str, params: list, close: list[float], index: list[str]) -> dict:
    return call(client, "signals.compute", {"name": name, "params": params, "close": close, "index": index})


def target_from_direction(client: EngineClient, direction: list, mode: str = "long_flat") -> list[float]:
    return call(client, "engine.target_position", {"direction": direction, "mode": mode})["values"]


def simulate(
    client: EngineClient,
    close: list[float],
    index: list[str],
    target: list[float],
    costs: dict,
    delay: int = 1,
    name: str = "strategy",
) -> dict:
    return call(
        client,
        "engine.simulate",
        {
            "close": close,
            "index": index,
            "target": target,
            "costs": costs,
            "delay": delay,
            "name": name,
        },
    )


def run_signal(
    client: EngineClient,
    close: list[float],
    index: list[str],
    signal_spec: dict,
    costs: dict,
    delay: int = 1,
    mode: str = "long_flat",
) -> dict:
    return call(
        client,
        "engine.run",
        {
            "close": close,
            "index": index,
            "signal": signal_spec,
            "mode": mode,
            "costs": costs,
            "sizing": {"method": "unit", "max_leverage": 1.0, "periods_per_year": 252},
            "delay": delay,
        },
    )


def walk_forward(
    client: EngineClient,
    close: list[float],
    index: list[str],
    candidates: list[dict],
    costs: dict,
    train: int,
    test: int,
    gap: int = 0,
    delay: int = 1,
    name: str = "walk_forward",
) -> dict:
    return call(
        client,
        "engine.walk_forward",
        {
            "close": close,
            "index": index,
            "candidates": candidates,
            "train": train,
            "test": test,
            "gap": gap,
            "mode": "long_flat",
            "costs": costs,
            "sizing": {"method": "unit", "max_leverage": 1.0, "periods_per_year": 252},
            "delay": delay,
            "name": name,
        },
    )


def splits_walk_forward(client: EngineClient, n: int, train: int, test: int, gap: int = 0) -> list[dict]:
    return call(client, "splits.walk_forward", {"n": n, "train": train, "test": test, "gap": gap})["folds"]


def purged_kfold(client: EngineClient, n: int, k: int = 5, embargo: int = 21) -> list[dict]:
    return call(client, "splits.purged_kfold", {"n": n, "k": k, "embargo": embargo, "purge": embargo})["folds"]


def summary(client: EngineClient, returns: list[float], periods_per_year: int = 252) -> dict:
    return call(client, "metrics.summary", {"returns": returns, "periods_per_year": periods_per_year})


def equity_curve(client: EngineClient, returns: list[float]) -> list[float]:
    return call(client, "metrics.equity_curve", {"returns": returns})["values"]


def drawdown(client: EngineClient, returns: list[float]) -> list[float]:
    return call(client, "metrics.drawdown", {"returns": returns})["values"]


def sharpe(client: EngineClient, returns: list[float], periods_per_year: int = 252) -> float:
    return call(client, "metrics.sharpe", {"returns": returns, "periods_per_year": periods_per_year})["value"]


def calmar(client: EngineClient, returns: list[float], periods_per_year: int = 252) -> float:
    return call(client, "metrics.calmar", {"returns": returns, "periods_per_year": periods_per_year})["value"]


def dsr(client: EngineClient, returns: list[float], n_trials: int, trial_sharpes: list[float] | None = None) -> float | None:
    args: dict = {"returns": returns, "n_trials": n_trials}
    if trial_sharpes is not None:
        args["trial_sharpes"] = trial_sharpes
    return call(client, "metrics.dsr", args)["value"]


def pbo(client: EngineClient, rows: list[list[float]], n_splits: int = 10) -> dict:
    return call(client, "metrics.pbo", {"rows": rows, "n_splits": n_splits})


def assert_causal(client: EngineClient, close: list[float], name: str, params: list) -> bool:
    result = call(client, "engine.assert_causal", {"close": close, "name": name, "params": params})
    return bool(result.get("causal"))


def scaled_costs(base: dict, multiplier: float) -> dict:
    out = dict(base)
    for key in ("commission_bps", "half_spread_bps", "slippage_bps", "borrow_bps_per_year"):
        out[key] = float(base.get(key, 0.0)) * float(multiplier)
    return out


def label_of(candidate: dict) -> str:
    params = candidate.get("params") or []
    inner = ", ".join(str(p) for p in params)
    return f"{candidate['name']}({inner})"
