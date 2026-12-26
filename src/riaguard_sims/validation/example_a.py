# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Example A: cost-drag reality check on synthetic stand-ins, citing PR #5 empirical numbers."""

from __future__ import annotations

from riaguard_sims.client import EngineClient
from riaguard_sims.validation import cliops
from riaguard_sims.validation.archive import load_archive, load_prereg
from riaguard_sims.validation.local_metrics import cagr as local_cagr
from riaguard_sims.validation.local_metrics import max_drawdown as local_maxdd


SLEEVE_ORDER = (
    "spy_bh",
    "sma_tranches",
    "core",
    "dip_momentum",
    "orb_daily",
    "clock_fx",
    "five_equal",
)

SLEEVE_LABELS = {
    "spy_bh": "SPY-like buy-and-hold",
    "sma_tranches": "3-tranche SMA overlay",
    "core": "riaguard Sharpe walk-forward",
    "dip_momentum": "Daily dip stand-in",
    "orb_daily": "Daily range-break stand-in",
    "clock_fx": "Daily clock stand-in",
    "five_equal": "Equal five-sleeve blend",
}


def _path(client: EngineClient, series: dict, window: str, warmup: int, bars: int, start: str) -> dict:
    seed = series[f"{window}_seed"]
    frame = cliops.synthetic_prices(
        client,
        {
            "n": warmup + bars,
            "seed": seed,
            "mu": series["mu"],
            "sigma": series["sigma"],
            "start": start,
        },
    )
    return frame


def _slice_scored(values: list, warmup: int) -> list:
    return values[warmup:]


def _sma_tranche_target(client: EngineClient, close: list[float]) -> list[float]:
    smas = [cliops.sma(client, close, n) for n in (50, 150, 200)]
    target = []
    for i, price in enumerate(close):
        votes = 0
        ready = True
        for series in smas:
            level = series[i]
            if level is None:
                ready = False
                break
            if price > level:
                votes += 1
        target.append((votes / 3.0) if ready else 0.0)
    return target


def _clock_target(n: int) -> list[float]:
    return [1.0 if i % 2 == 0 else 0.0 for i in range(n)]


def _orb_target(close: list[float], high: list[float], low: list[float]) -> list[float]:
    target = [0.0]
    state = 0.0
    for i in range(1, len(close)):
        if close[i] > high[i - 1]:
            state = 1.0
        elif close[i] < low[i - 1]:
            state = 0.0
        target.append(state)
    return target


def _dip_target(close: list[float], high: list[float], low: list[float]) -> list[float]:
    n = len(close)
    target = [0.0] * n
    hold_until = -1
    for i in range(n):
        span = high[i] - low[i]
        if span > 0 and (close[i] - low[i]) / span <= 0.20:
            hold_until = i + 2
        if i <= hold_until:
            target[i] = 1.0
    return target


def _blend(targets: list[list[float]]) -> list[float]:
    n = len(targets[0])
    return [sum(row[i] for row in targets) / len(targets) for i in range(n)]


def _trades_per_year(position: list[float], periods_per_year: int = 252) -> float:
    changes = 0
    prev = 0.0
    for value in position:
        if abs(value - prev) > 1e-12:
            changes += 1
        prev = value
    years = max(len(position) / periods_per_year, 1e-9)
    return changes / years


def _regime_labels(close: list[float], sma200: list) -> list[str]:
    labels = []
    peak = close[0]
    rets = [0.0]
    for i in range(1, len(close)):
        rets.append(close[i] / close[i - 1] - 1.0)
    vol = []
    for i in range(len(close)):
        window = rets[max(0, i - 20) : i + 1]
        mean = sum(window) / len(window)
        var = sum((x - mean) ** 2 for x in window) / max(len(window) - 1, 1)
        vol.append(var ** 0.5)
    median_vol = sorted(vol)[len(vol) // 2]
    for i, price in enumerate(close):
        peak = max(peak, price)
        trend = sma200[i]
        drawdown = price / peak - 1.0
        look = close[i] / close[max(0, i - 60)] - 1.0 if i >= 60 else 0.0
        if drawdown <= -0.10:
            labels.append("bear_drawdown")
        elif vol[i] > median_vol * 1.25:
            labels.append("high_rate_inflation")
        elif trend is not None and price > trend and vol[i] <= median_vol:
            labels.append("bull_low_vol")
        elif abs(look) < 0.03:
            labels.append("sideways_choppy")
        else:
            labels.append("other")
    return labels


def _regime_table(client: EngineClient, labels: list[str], sleeve_rets: list[float], spy_rets: list[float]) -> dict:
    names = ("bull_low_vol", "bear_drawdown", "high_rate_inflation", "sideways_choppy")
    out = {}
    for name in names:
        idx = [i for i, label in enumerate(labels) if label == name]
        if len(idx) < 10:
            out[name] = {"n_days": len(idx), "sleeve_CAGR": None, "spy_CAGR": None, "excess_CAGR": None}
            continue
        sleeve = [sleeve_rets[i] for i in idx]
        spy = [spy_rets[i] for i in idx]
        sleeve_cagr = local_cagr(sleeve)
        spy_cagr = local_cagr(spy)
        out[name] = {
            "n_days": len(idx),
            "sleeve_CAGR": sleeve_cagr,
            "spy_CAGR": spy_cagr,
            "excess_CAGR": sleeve_cagr - spy_cagr,
            "sleeve_maxDD": local_maxdd(sleeve),
            "spy_maxDD": local_maxdd(spy),
        }
    return out


def _score_window(
    client: EngineClient,
    frames: dict,
    window: str,
    prereg: dict,
    multiplier: float,
) -> dict:
    spec = prereg["example_a"]
    warmup = spec["warmup_bars"]
    costs = cliops.scaled_costs(prereg["costs_1x"], multiplier)
    delay = prereg["delay_bars"]
    scored = {}
    targets = {}
    paths = {}
    for key, frame in frames.items():
        if key.startswith("_"):
            continue
        paths[key] = {
            "close": frame["close"],
            "high": frame["high"],
            "low": frame["low"],
            "index": frame["index"],
        }
    spy = paths["spy"]
    qqq = paths["qqq"]
    fx = paths["fx"]
    index = paths["index"]

    cache = frames.setdefault("_targets", {})
    if "spy_bh" not in cache:
        cache["spy_bh"] = [1.0] * len(spy["close"])
        cache["sma_tranches"] = _sma_tranche_target(client, qqq["close"])
        cache["clock_fx"] = _clock_target(len(fx["close"]))
        cache["orb_daily"] = _orb_target(index["close"], index["high"], index["low"])
        cache["dip_momentum"] = _dip_target(spy["close"], spy["high"], spy["low"])
        cache["sma200"] = cliops.sma(client, spy["close"], 200)
    targets["spy_bh"] = cache["spy_bh"]
    targets["sma_tranches"] = cache["sma_tranches"]
    targets["clock_fx"] = cache["clock_fx"]
    targets["orb_daily"] = cache["orb_daily"]
    targets["dip_momentum"] = cache["dip_momentum"]

    candidates = load_prereg()["example_b"]["dsp_candidates"]
    core_key = f"core_{multiplier}"
    if core_key not in cache:
        cache[core_key] = cliops.walk_forward(
            client,
            spy["close"],
            spy["index"],
            candidates,
            costs,
            train=252,
            test=63,
            gap=0,
            delay=delay,
            name="core_sharpe_wf",
        )
    core = cache[core_key]
    # Align core to the scored window: walk-forward returns start after the first train fold.
    # Re-simulate a long-flat core target on the full path by holding the walk-forward position
    # after delay, padded with cash before the first out-of-sample bar.
    core_target_full = [0.0] * len(spy["close"])
    # engine.walk_forward already applied delay; reconstruct a target from its position by shifting back.
    core_pos = core["position"]
    core_index = core["index"]
    index_map = {stamp: i for i, stamp in enumerate(spy["index"])}
    for stamp, pos in zip(core_index, core_pos):
        loc = index_map.get(stamp)
        if loc is None:
            continue
        # position is already delayed; the target that produced it sat one bar earlier.
        src = max(loc - delay, 0)
        core_target_full[src] = float(pos)
    targets["core"] = core_target_full
    targets["five_equal"] = _blend(
        [targets["core"], targets["sma_tranches"], targets["dip_momentum"], targets["orb_daily"], targets["clock_fx"]]
    )

    underlier = {
        "spy_bh": spy,
        "sma_tranches": qqq,
        "core": spy,
        "dip_momentum": spy,
        "orb_daily": index,
        "clock_fx": fx,
        "five_equal": spy,
    }
    # five_equal is scored on SPY-like returns of the blended target; the blend mixes underliers,
    # so rebuild five_equal as the average of sleeve net returns after each sleeve is simulated
    # on its own underlier. That matches an equal-capital blend better than one mixed target.
    sleeve_sims = {}
    for name in ("spy_bh", "sma_tranches", "core", "dip_momentum", "orb_daily", "clock_fx"):
        path = underlier[name]
        sim = cliops.simulate(client, path["close"], path["index"], targets[name], costs, delay=delay, name=name)
        sleeve_sims[name] = sim

    n_scored = spec["selection_bars"] if window == "selection" else spec["holdout_bars"]
    blend_rets = []
    blend_equity_rets_len = n_scored
    for i in range(blend_equity_rets_len):
        loc = warmup + i
        blend_rets.append(
            sum(sleeve_sims[name]["returns"][loc] for name in ("core", "sma_tranches", "dip_momentum", "orb_daily", "clock_fx"))
            / 5.0
        )

    sleeves = {}
    for name in ("spy_bh", "sma_tranches", "core", "dip_momentum", "orb_daily", "clock_fx"):
        sim = sleeve_sims[name]
        rets = sim["returns"][warmup : warmup + n_scored]
        pos = sim["position"][warmup : warmup + n_scored]
        stats = cliops.summary(client, rets)
        keep_curves = window == "holdout" and multiplier == 1.0
        sleeves[name] = {
            "stats": stats,
            "trades_per_year": _trades_per_year(pos),
            "returns": rets,
            "equity": cliops.equity_curve(client, rets) if keep_curves else [],
            "drawdown": cliops.drawdown(client, rets) if keep_curves else [],
            "position": pos,
        }
    blend_stats = cliops.summary(client, blend_rets)
    keep_curves = window == "holdout" and multiplier == 1.0
    sleeves["five_equal"] = {
        "stats": blend_stats,
        "trades_per_year": (
            sleeves["core"]["trades_per_year"]
            + sleeves["sma_tranches"]["trades_per_year"]
            + sleeves["dip_momentum"]["trades_per_year"]
            + sleeves["orb_daily"]["trades_per_year"]
            + sleeves["clock_fx"]["trades_per_year"]
        )
        / 5.0,
        "returns": blend_rets,
        "equity": cliops.equity_curve(client, blend_rets) if keep_curves else [],
        "drawdown": cliops.drawdown(client, blend_rets) if keep_curves else [],
        "position": [],
    }
    regimes = {}
    if multiplier == 1.0:
        spy_close = spy["close"][warmup : warmup + n_scored]
        sma200 = cache["sma200"][warmup : warmup + n_scored]
        labels = _regime_labels(spy_close, sma200)
        regimes = {
            name: _regime_table(client, labels, sleeves[name]["returns"], sleeves["spy_bh"]["returns"])
            for name in ("sma_tranches", "core", "dip_momentum", "orb_daily", "clock_fx", "five_equal")
        }
    scored["sleeves"] = sleeves
    scored["regimes"] = regimes
    scored["index"] = spy["index"][warmup : warmup + n_scored]
    scored["cost_multiplier"] = multiplier
    scored["window"] = window
    return scored


def run_example_a(client: EngineClient) -> dict:
    prereg = load_prereg()
    spec = prereg["example_a"]
    archive = load_archive()
    windows = {}
    for window, start_key, bars_key in (
        ("selection", "selection_start", "selection_bars"),
        ("holdout", "holdout_start", "holdout_bars"),
    ):
        frames = {
            name: _path(client, series, window, spec["warmup_bars"], spec[bars_key], spec[start_key])
            for name, series in spec["series"].items()
        }
        windows[window] = {}
        for multiplier in prereg["cost_multipliers"]:
            windows[window][str(multiplier)] = _score_window(client, frames, window, prereg, multiplier)
    # Drop bulky return series from the published JSON except holdout 1x curves used by charts.
    published = {
        "selection": {},
        "holdout": {},
    }
    curves = {}
    for window in ("selection", "holdout"):
        for multiplier, block in windows[window].items():
            published[window][multiplier] = {
                "sleeves": {
                    name: {
                        "stats": row["stats"],
                        "trades_per_year": row["trades_per_year"],
                    }
                    for name, row in block["sleeves"].items()
                },
                "regimes": block["regimes"] if multiplier == "1.0" else {},
            }
            if window == "holdout" and multiplier == "1.0":
                curves = {
                    "index": block["index"],
                    "sleeves": {
                        name: {"equity": row["equity"], "drawdown": row["drawdown"]}
                        for name, row in block["sleeves"].items()
                    },
                }
    causal_close = cliops.synthetic_prices(
        client,
        {
            "n": 80,
            "seed": spec["series"]["spy"]["selection_seed"],
            "mu": spec["series"]["spy"]["mu"],
            "sigma": spec["series"]["spy"]["sigma"],
            "start": spec["selection_start"],
        },
    )["close"]
    causal = cliops.assert_causal(client, causal_close, "ema_cross", [20, 80])
    delay_rejected = False
    try:
        cliops.run_signal(
            client,
            [100.0, 101.0, 102.0, 101.5],
            ["2016-01-04", "2016-01-05", "2016-01-06", "2016-01-07"],
            {"name": "buy_and_hold", "params": []},
            prereg["costs_1x"],
            delay=0,
            mode="long_only",
        )
    except Exception:
        delay_rejected = True
    return {
        "empirical": {
            "source": archive["source"],
            "windows": archive["windows"],
            "headline": archive["headline"],
            "cost_sweeps": archive["cost_sweeps"],
            "regimes_holdout_1x": archive["regimes_holdout_1x"],
            "labels": archive["labels"],
        },
        "synthetic": published,
        "curves": curves,
        "checks": {
            "causal_ema_cross": causal,
            "delay_zero_rejected": delay_rejected,
            "selection_seeds": [series["selection_seed"] for series in spec["series"].values()],
            "holdout_seeds": [series["holdout_seed"] for series in spec["series"].values()],
        },
        "labels": SLEEVE_LABELS,
        "order": list(SLEEVE_ORDER),
    }
