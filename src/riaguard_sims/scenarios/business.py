# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Fictional small-business simulation. All series come from the riaguard CLI."""

from __future__ import annotations

import math

from riaguard_sims.client import EngineClient
from riaguard_sims.formatutil import cite, day, money, pct
from riaguard_sims.narrate import (
    narrate_ai,
    narrate_drawdown,
    narrate_equity,
    narrate_offline,
    narrate_prices,
    narrate_quality,
    narrate_summary,
    quote_alert,
)
from riaguard_sims.portfolio import portfolio_returns, position_changes, scale_to_notional, simple_returns
from riaguard_sims.scenarios import DISCLAIMER, load_spec
from riaguard_sims.session import ScenarioResult, Session


def _bars(frame: dict) -> dict:
    return {key: frame[key] for key in ("index", "open", "high", "low", "close", "volume")}


def _signal(spec: dict) -> dict:
    return {"name": spec["name"], "params": list(spec["params"])}


def run(client: EngineClient) -> ScenarioResult:
    spec = load_spec("business")
    plan = spec["planning"]
    series = spec["series"]
    costs = spec["costs"]
    ses = Session(client)
    ctx: dict = {}

    ses.call(
        "offline",
        "Confirm the run stays offline",
        "A business reading should not depend on a live market feed. The contract's fetch op stays on the synthetic fallback when the network is disallowed.",
        "data.fetch",
        {"allow_network": False, "ticker": "SYNTH"},
        narrate_offline,
    )

    for key, label, notional in (
        ("cash", "treasury-like cash sleeve", plan["cash_notional"]),
        ("reserves", "investment-reserve sleeve", plan["reserve_notional"]),
        ("inputs", "input-cost index", None),
    ):
        response = ses.call(
            f"{key}_prices",
            f"Synthetic {label}",
            f"The {label} is a seeded geometric path inside riaguard. The seed and the drift and volatility are fixed in the scenario file so the same CLI revision repeats it.",
            "data.synthetic_prices",
            series[key],
            lambda resp, label=label, row=series[key], notional=notional: narrate_prices(label, row, resp, notional),
        )
        ctx[key] = response["result"]

    for key, label in (
        ("reserves", "investment-reserve"),
        ("cash", "cash-sleeve"),
        ("inputs", "input-cost"),
    ):
        ses.call(
            f"{key}_quality",
            f"Quality check on the {label} bars",
            "Before any metric, check whether the synthetic bars are internally consistent and how they sit on the approximate exchange calendar.",
            "quality.check_bars",
            _bars(ctx[key]),
            lambda resp, label=label: narrate_quality(label, resp),
        )

    cash_dollars = scale_to_notional(ctx["cash"]["close"], plan["cash_notional"])
    reserve_dollars = scale_to_notional(ctx["reserves"]["close"], plan["reserve_notional"])
    ctx["cash_returns"] = simple_returns(ctx["cash"]["close"])
    ctx["reserve_returns"] = simple_returns(ctx["reserves"]["close"])
    ctx["blend_returns"] = portfolio_returns([cash_dollars, reserve_dollars])
    ctx["blend_dollars"] = [c + r for c, r in zip(cash_dollars, reserve_dollars)]

    ses.call(
        "cash_summary",
        "Metrics on the cash sleeve",
        "The cash sleeve is the low-volatility synthetic path. Its summary says how noisy that reserve of operating money was in this scenario.",
        "metrics.summary",
        {"returns": ctx["cash_returns"], "periods_per_year": 252},
        lambda resp: narrate_summary("cash-sleeve returns", resp),
    )
    reserve_summary = ses.call(
        "reserve_summary",
        "Metrics on the investment reserves",
        "The reserve sleeve is the part of the scenario exposed to wider synthetic moves. The summary is the baseline before any overlay is discussed.",
        "metrics.summary",
        {"returns": ctx["reserve_returns"], "periods_per_year": 252},
        lambda resp: narrate_summary("reserve-sleeve returns", resp),
    )
    blend_summary = ses.call(
        "blend_summary",
        "Metrics on cash plus reserves",
        "The owner in the scenario holds both sleeves at once. The blend is their dollar sum, and these returns are that combined path.",
        "metrics.summary",
        {"returns": ctx["blend_returns"], "periods_per_year": 252},
        lambda resp: narrate_summary("blended cash-plus-reserves returns", resp),
    )
    ses.call(
        "reserve_drawdown",
        "Drawdown path of the reserves",
        "The summary reports the worst drawdown as one number. The drawdown series shows when that trough happened.",
        "metrics.drawdown",
        {"returns": ctx["reserve_returns"]},
        lambda resp: narrate_drawdown("reserve sleeve", resp, ctx["reserves"]["index"]),
    )
    ses.call(
        "blend_equity",
        "Equity curve of the blend",
        "Compounding the blended returns shows how the combined synthetic sleeves finished relative to where they started, before any story about what to do next.",
        "metrics.equity_curve",
        {"returns": ctx["blend_returns"]},
        lambda resp: narrate_equity("blended sleeves", resp),
    )

    log_reserves = [math.log(c) for c in ctx["reserves"]["close"]]
    log_inputs = [math.log(c) for c in ctx["inputs"]["close"]]
    hedge = ses.call(
        "hedge",
        "How reserves moved with input costs",
        "The business in the scenario is exposed to an input-cost index and also holds investment reserves. A Kalman hedge regression estimates how the log reserve index moved with the log input-cost index, bar by bar.",
        "streaming.kalman_hedge",
        {"x": log_inputs, "y": log_reserves, "delta": 1e-4, "r": 1e-3},
        lambda resp: _narrate_hedge(resp),
    )
    trend = ses.call(
        "reserve_trend",
        "Trend of the reserve sleeve",
        "A causal Kalman local-linear trend separates a slow level from a per-bar slope. The sign of the slope is a plain description of whether the log reserve index was rising or falling at that bar.",
        "streaming.kalman_trend",
        {"values": log_reserves, "q_level": 1e-4, "q_slope": 1e-6, "r": 1e-2},
        lambda resp: _narrate_trend(resp, ctx["reserves"]["index"]),
    )
    zscore = ses.call(
        "reserve_zscore",
        "Unusual reserve moves",
        "A rolling z-score marks reserve returns that sit far from their own recent window. It is a description of the synthetic path, not a trading signal by itself.",
        "streaming.rolling_zscore",
        {"values": ctx["reserve_returns"], "n": spec["zscore_window"]},
        lambda resp: _narrate_zscore(resp, ctx, spec["zscore_window"], spec["zscore_flag"]),
    )

    overlay = spec["overlay"]
    signal = _signal(overlay)
    ses.call(
        "overlay_signal",
        "EMA cross on the reserves",
        "An EMA cross compares a faster and a slower causal average of the reserve closes. The score is the fast average divided by the slow average, minus one. Direction flips when that score crosses zero, after the slow window has filled.",
        "signals.compute",
        {"name": signal["name"], "params": signal["params"], "close": ctx["reserves"]["close"], "index": ctx["reserves"]["index"]},
        lambda resp: _narrate_signal(resp),
    )
    alerts = ses.call(
        "alerts",
        "Alerts when the EMA direction changed",
        "explain.alerts writes one record each time the signal's direction changes. The record stores the score, the threshold, the filter values, and a hash of the config. It does not send an order.",
        "explain.alerts",
        {
            "symbol": "RESERVES",
            "close": ctx["reserves"]["close"],
            "index": ctx["reserves"]["index"],
            "signal": signal,
            "lookback_inputs": 5,
        },
        lambda resp: _narrate_alerts(resp),
    )
    hash_config = {
        "signal": {
            "name": "ema_cross",
            "params": list(overlay["params"]),
            "threshold": 0.0,
            "kind": "dsp",
        }
    }
    ses.call(
        "config_hash",
        "Hash of the alert config",
        "The same config can be hashed on its own. If the hash matches the alerts, the records belong to this request and not to some other parameter set.",
        "explain.config_hash",
        {"config": hash_config},
        lambda resp: _narrate_hash(resp, alerts),
    )

    overlay_run = ses.call(
        "overlay_backtest",
        "Hypothetical long-flat overlay on the reserves",
        "engine.run simulates holding the EMA direction when it is positive and holding nothing when it is not, with a one-bar delay and the scenario's cost model. The position is hypothetical. Nothing is sent to a broker.",
        "engine.run",
        {
            "close": ctx["reserves"]["close"],
            "index": ctx["reserves"]["index"],
            "signal": signal,
            "mode": overlay["mode"],
            "costs": costs,
            "sizing": {"method": "unit", "max_leverage": 1.0, "periods_per_year": 252},
            "delay": 1,
        },
        lambda resp: _narrate_engine(resp, "long-flat EMA overlay"),
    )
    hold_run = ses.call(
        "hold_backtest",
        "Hypothetical buy-and-hold on the same reserves",
        "The same engine, costs, and delay, with a buy-and-hold signal, is the comparison path: stay invested in the synthetic reserve index the whole time.",
        "engine.run",
        {
            "close": ctx["reserves"]["close"],
            "index": ctx["reserves"]["index"],
            "signal": {"name": "buy_and_hold", "params": []},
            "mode": "long_only",
            "costs": costs,
            "sizing": {"method": "unit", "max_leverage": 1.0, "periods_per_year": 252},
            "delay": 1,
        },
        lambda resp: _narrate_engine(resp, "buy-and-hold"),
    )
    position = overlay_run["result"]["position"]
    ses.call(
        "overlay_costs",
        "Costs charged on the overlay's position changes",
        "costs.apply itemises the per-side cost and the hypothetical cost of each position change the overlay made. It does not submit those changes.",
        "costs.apply",
        {**costs, "dpos": position_changes(position), "position": position},
        lambda resp: _narrate_costs(resp),
    )

    period = ses.call(
        "input_period",
        "Dominant cycle in the input-cost index",
        "The input-cost series was generated with a planted cycle plus noise. dominant_period reads the whole sample with Welch's method and reports the strongest period inside the requested band. It describes the finished sample. It is not a causal forecast.",
        "spectral.dominant_period",
        {"values": ctx["inputs"]["close"], "min_period": 10, "max_period": 120},
        lambda resp: _narrate_period(resp, series["inputs"]),
    )
    butter = ses.call(
        "input_filter_design",
        "Design a causal low-pass for that cycle",
        "butter_lowpass returns the coefficients of a Butterworth filter that keeps cycles longer than the cutoff and attenuates faster ones. The simulation then runs those coefficients through a causal IIR, which uses only current and past samples.",
        "spectral.butter_lowpass",
        {"cutoff_period": 48, "order": 2},
        lambda resp: _narrate_butter(resp),
    )
    coeff = butter["result"]
    ses.call(
        "input_filter",
        "Filter the input-cost index causally",
        "streaming.iir applies the Butterworth coefficients one bar at a time. The last filtered value is a smoothed log level, not a price to trade.",
        "streaming.iir",
        {"values": log_inputs, "b": coeff["b"], "a": coeff["a"]},
        lambda resp: _narrate_iir(resp, log_inputs),
    )
    ses.call(
        "ai_status",
        "Confirm the model explainer is off",
        "The numeric alerts already carry their inputs. This call checks that the optional AI layer was not used to draft extra text.",
        "ai.status",
        {},
        narrate_ai,
    )

    highlights = _highlights(ctx, plan, reserve_summary, blend_summary, hedge, trend, zscore, alerts, overlay_run, hold_run, period)
    considerations = _considerations(highlights, plan, alerts)
    return ScenarioResult(
        scenario_id="business",
        title=spec["title"],
        persona=spec["persona"],
        engine_name=client.name,
        engine_command=list(client.command),
        disclaimer=DISCLAIMER,
        steps=ses.steps,
        considerations=considerations,
        highlights=highlights,
        planning=plan,
    )


def _narrate_hedge(response: dict) -> str:
    result = response["result"]
    beta, alpha = result["beta"], result["alpha"]
    mid = len(beta) // 2
    return (
        "streaming.kalman_hedge estimated y = beta * x + alpha, with y the log of the reserve "
        "index and x the log of the input-cost index. The innovation is the one-bar forecast "
        "error using the prior beta and alpha, and variance is the variance of that error.\n\n"
        f"Halfway through the sample, {cite('beta', beta[mid])} and {cite('alpha', alpha[mid])}. "
        f"On the last bar, {cite('beta', beta[-1])}, {cite('alpha', alpha[-1])}, "
        f"{cite('innovation', result['innovation'][-1])}, and "
        f"{cite('variance', result['variance'][-1])}. "
        "A beta near 1 would mean the two log indexes had been moving by similar amounts. "
        "A beta near 0 would mean the reserve log index had little estimated co-movement with "
        "the input-cost log index over the recent bars. This is a description of two synthetic "
        "series. It is not an instruction to hedge, to buy, or to sell."
    )


def _narrate_trend(response: dict, index: list[str]) -> str:
    slope = response["result"]["slope"]
    level = response["result"]["level"]
    warmup = 20
    signs = []
    flips = 0
    for value in slope[warmup:]:
        sign = 0 if value == 0 else (1 if value > 0 else -1)
        if signs and sign != 0 and signs[-1] != 0 and sign != signs[-1]:
            flips += 1
        if sign != 0:
            signs.append(sign)
    negative = sum(1 for value in slope[warmup:] if value < 0)
    last = slope[-1]
    direction = "falling" if last < 0 else "rising" if last > 0 else "flat"
    return (
        "streaming.kalman_trend on the log reserve closes returned a level and a slope per bar. "
        f"The last bar, {day(index[-1])}, has {cite('level', level[-1])} and {cite('slope', last)}. "
        f"The slope is negative on {negative} bars after the first {warmup}, out of "
        f"{len(slope) - warmup}, and the sign of the slope changes {flips} times in that span. "
        f"The last slope is {direction}. "
        "If that per-bar log slope persisted for 252 bars it would be about "
        f"{pct(last * 252)} in log terms. That annualisation is arithmetic on the CLI slope, "
        "not a separate metric, and the slope will not actually stay constant. "
        "A sign change is a change in the filter's estimated direction, which this report calls "
        "a regime shift of the synthetic reserve index. It is not a forecast that the next regime "
        "will match the last one."
    )


def _narrate_zscore(response: dict, ctx: dict, window: int, flag: float) -> str:
    values = response["result"]["values"]
    index = ctx["reserves"]["index"]
    returns = ctx["reserve_returns"]
    flagged = []
    finite = []
    for i, value in enumerate(values):
        if value is None:
            continue
        finite.append((abs(value), i, value))
        if abs(value) >= flag:
            flagged.append((abs(value), i, value))
    finite.sort(reverse=True)
    bits = []
    for _, i, value in finite[:3]:
        bits.append(
            f"{day(index[i])} had z {cite('z', value)} on a reserve return of {cite('return', returns[i])} ({pct(returns[i])})"
        )
    flag_sentence = (
        f"{len(flagged)} bars reached an absolute z-score of {flag} or more."
        if flagged
        else f"No bar reached an absolute z-score of {flag}."
    )
    listed = "; ".join(bits) if bits else "none"
    return (
        f"streaming.rolling_zscore used a window of {window} bars on reserve returns. "
        f"Early bars are null until the window is full. {flag_sentence} "
        f"The largest absolute readings were: {listed}. "
        "A large z-score means that bar's return was far from the recent window's own mean, "
        "in units of that window's standard deviation. It does not say what the owner should trade."
    )


def _narrate_signal(response: dict) -> str:
    result = response["result"]
    direction = result["direction"]
    score = result["score"]
    last_i = len(score) - 1
    while last_i > 0 and score[last_i] is None:
        last_i -= 1
    ups = sum(1 for value in direction if value == 1 or value == 1.0)
    flats = sum(1 for value in direction if value == 0 or value == 0.0)
    downs = sum(1 for value in direction if value == -1 or value == -1.0)
    return (
        "signals.compute returned a direction, a score, and the two EMA levels on every bar. "
        f"Counts of direction values: up {ups}, flat {flats}, down {downs}. "
        f"The last finite score is {cite('score', score[last_i])} with "
        f"{cite('direction', direction[last_i])}, "
        f"{cite('ema_fast', result['features']['ema_fast'][last_i])}, and "
        f"{cite('ema_slow', result['features']['ema_slow'][last_i])}. "
        "Direction is the sign of the score after the slow EMA has warmed up, and zero before that. "
        "A positive score means the fast average sat above the slow average on that bar."
    )


def _narrate_alerts(response: dict) -> str:
    alerts = response["result"]["alerts"]
    if not alerts:
        return (
            "explain.alerts returned an empty list. The EMA direction did not change after the "
            "warm-up on this synthetic path, so there was nothing to flag."
        )
    downs = [row for row in alerts if row["crossed"] == "down"]
    chosen = [alerts[0]]
    if downs:
        chosen.append(downs[0])
    if alerts[-1] not in chosen:
        chosen.append(alerts[-1])
    quoted = "\n\n".join(quote_alert(row) for row in chosen)
    return (
        f"explain.alerts returned {len(alerts)} direction changes on symbol RESERVES. "
        f"{sum(1 for row in alerts if row['crossed'] == 'up')} crossed up and "
        f"{sum(1 for row in alerts if row['crossed'] == 'down')} crossed down. "
        "A change is recorded when today's direction differs from yesterday's. "
        "The score is the fast EMA divided by the slow EMA, minus one, and the threshold on "
        "this signal is zero, so an up-cross means that ratio moved from at or below 1 to above 1 "
        "(or left the warm-up flat state). A down-cross means the opposite. "
        "The filter values are stored on the alert so a reader can see the two averages that "
        "produced the score.\n\n"
        + quoted
    )


def _narrate_hash(response: dict, alerts_response: dict) -> str:
    digest = response["result"]["config_hash"]
    alerts = alerts_response["result"]["alerts"]
    alert_hash = alerts[0]["config_hash"] if alerts else None
    same = alert_hash == digest
    return (
        f"explain.config_hash returned {cite('config_hash', digest)} for the EMA config "
        "(name, params, threshold 0, kind dsp). "
        f"The first alert's config_hash is {cite('alert_config_hash', alert_hash)}. "
        + (
            "They match, so the alerts were produced from that config."
            if same
            else "They differ. The alert hash covers the config object the CLI actually stored, which should be compared field by field in result.json before anyone relies on it."
        )
    )


def _narrate_engine(response: dict, label: str) -> str:
    result = response["result"]
    stats = result["stats"]
    return (
        f"engine.run for the {label} is named {cite('strategy', stats['strategy'])}. "
        f"It reported {cite('CAGR', stats['CAGR'])} ({pct(stats['CAGR'])}), "
        f"{cite('vol', stats['vol'])} ({pct(stats['vol'])}), "
        f"{cite('Sharpe', stats['Sharpe'])}, {cite('Sortino', stats['Sortino'])}, "
        f"{cite('Calmar', stats['Calmar'])}, {cite('maxDD', stats['maxDD'])} ({pct(stats['maxDD'])}), "
        f"{cite('maxDD_bars', stats['maxDD_bars'])}, {cite('hit_rate', stats['hit_rate'])}, "
        f"{cite('exposure', stats['exposure'])}, {cite('turnover', stats['turnover'])}, and "
        f"{cite('cost_drag_bps_yr', stats['cost_drag_bps_yr'])}. "
        "Exposure is the average absolute position. Turnover is the annualised sum of absolute "
        "position changes. cost_drag_bps_yr is the average simulated cost, scaled to basis points "
        "per year. The equity path is hypothetical research output. The engine does not place orders."
    )


def _narrate_costs(response: dict) -> str:
    result = response["result"]
    trade = [v for v in result["trade_cost"] if v is not None]
    holding = [v for v in result["holding_cost"] if v is not None]
    trade_sum = sum(trade)
    holding_sum = sum(holding)
    return (
        f"costs.apply reported {cite('per_side_bps', result['per_side_bps'])}. "
        "That is commission plus half-spread plus slippage, in basis points of traded notional. "
        f"Adding the trade_cost values the CLI returned gives {trade_sum:.6f}. "
        f"Adding the holding_cost values gives {holding_sum:.6f}. "
        "Those sums are arithmetic on the CLI arrays. Holding cost is zero when the cost model "
        "has no borrow charge and the overlay does not go short. "
        "A cost figure is a research charge on a simulated position change, not a bill and not an order."
    )


def _narrate_period(response: dict, spec: dict) -> str:
    value = response["result"]["value"]
    return (
        f"spectral.dominant_period returned {cite('value', value)} bars. "
        f"The generator planted a cycle of {spec['cycle_period']} bars with amplitude {spec['cycle_amp']}, "
        "plus Gaussian noise, so the estimated peak does not have to land on the planted period exactly. "
        "The estimate uses the whole sample. A reader looking at this number has already seen the future "
        "bars of this synthetic window. It is a description, not a live signal."
    )


def _narrate_butter(response: dict) -> str:
    result = response["result"]
    return (
        f"spectral.butter_lowpass with cutoff_period 48 and order 2 returned "
        f"b = {result['b']} and a = {result['a']}. "
        "These coefficients pass cycles longer than 48 bars more readily than shorter ones. "
        "They are filter weights, not prices and not position sizes."
    )


def _narrate_iir(response: dict, log_inputs: list[float]) -> str:
    values = response["result"]["values"]
    return (
        "streaming.iir ran the Butterworth coefficients on the log input-cost index. "
        f"The last raw log close is {cite('log_close', log_inputs[-1])} and the last filtered "
        f"value is {cite('filtered', values[-1])}. "
        "The filter is causal: each output uses the current sample and earlier samples only. "
        "This simulation does not use the non-causal zero-phase smoother for any alert or hypothetical position."
    )


def _highlights(ctx, plan, reserve_summary, blend_summary, hedge, trend, zscore, alerts, overlay_run, hold_run, period) -> dict:
    cash_end = plan["cash_notional"] * ctx["cash"]["close"][-1] / ctx["cash"]["close"][0]
    reserve_end = plan["reserve_notional"] * ctx["reserves"]["close"][-1] / ctx["reserves"]["close"][0]
    values = zscore["result"]["values"]
    finite = [(abs(v), v) for v in values if v is not None]
    max_abs, max_z = max(finite) if finite else (None, None)
    return {
        "cash_ending_dollars": cash_end,
        "reserve_ending_dollars": reserve_end,
        "blend_ending_dollars": ctx["blend_dollars"][-1],
        "cash_months_cover": cash_end / plan["monthly_operating_outflow"],
        "reserve_summary": reserve_summary["result"],
        "blend_summary": blend_summary["result"],
        "last_beta": hedge["result"]["beta"][-1],
        "last_slope": trend["result"]["slope"][-1],
        "max_abs_z": max_abs,
        "max_z": max_z,
        "alert_count": len(alerts["result"]["alerts"]),
        "first_alert": alerts["result"]["alerts"][0] if alerts["result"]["alerts"] else None,
        "overlay_stats": overlay_run["result"]["stats"],
        "hold_stats": hold_run["result"]["stats"],
        "dominant_period": period["result"]["value"],
    }


def _considerations(highlights: dict, plan: dict, alerts_response: dict) -> list[str]:
    months = highlights["cash_months_cover"]
    target = plan["cash_months_target"]
    outflow = plan["monthly_operating_outflow"]
    cash_note = (
        f"The scenario's planning note asks whether the cash sleeve covers {target} months of "
        f"a {money(outflow)} operating outflow. Scaling the CLI cash index to the starting "
        f"notional leaves {money(highlights['cash_ending_dollars'])}, about {months:.2f} months of that outflow. "
        + (
            "That is at least the figure written in the note."
            if months >= target
            else "That is under the figure written in the note."
        )
        + " The comparison is against the note in this file, not a rule about how much cash a business should hold."
    )
    reserve_dd = highlights["reserve_summary"]["maxDD"]
    review = plan["reserve_drawdown_review"]
    dd_note = (
        f"The reserve summary maxDD is {cite('maxDD', reserve_dd)} ({pct(reserve_dd)}). "
        f"The planning note uses {cite('reserve_drawdown_review', review)} as the drawdown at which "
        "this fictional owner wanted to re-read the reserve sleeve. "
        + (
            "The synthetic path reached that mark."
            if reserve_dd <= review
            else "The synthetic path did not reach that mark."
        )
        + " Re-reading is not the same as selling. This tool will not turn the comparison into an order."
    )
    beta = highlights["last_beta"]
    if abs(beta) < 0.15:
        beta_reading = "That is near zero, so this sample does not show the two logs moving together at the end."
    elif abs(beta) > 0.8:
        beta_reading = "That is near one, so the two logs had been moving by similar amounts at the end of this sample."
    else:
        beta_reading = "That sits between zero and one, so the estimated co-movement at the end of this sample was partial rather than one-for-one."
    beta_note = (
        f"The last Kalman beta of reserves on input costs is {cite('beta', beta)}. {beta_reading} "
        "The number describes these two synthetic series only. A real business would bring its own books "
        "to an adviser rather than treat this beta as a hedge ratio to implement."
    )
    overlay = highlights["overlay_stats"]
    hold = highlights["hold_stats"]
    milder = overlay["maxDD"] > hold["maxDD"]
    lower_growth = overlay["CAGR"] < hold["CAGR"]
    if milder and lower_growth:
        tradeoff = "On this path the overlay's drawdown is milder and its CAGR is lower."
    elif milder and not lower_growth:
        tradeoff = "On this path the overlay's drawdown is milder and its CAGR is not lower."
    elif lower_growth:
        tradeoff = "On this path the overlay's CAGR is lower and its drawdown is not milder."
    else:
        tradeoff = "On this path the overlay is neither milder in drawdown nor lower in CAGR than buy-and-hold."
    overlay_note = (
        f"On this path the hypothetical long-flat overlay reported maxDD {cite('maxDD', overlay['maxDD'])} "
        f"and CAGR {cite('CAGR', overlay['CAGR'])}, against buy-and-hold maxDD {cite('maxDD', hold['maxDD'])} "
        f"and CAGR {cite('CAGR', hold['CAGR'])}. "
        f"Overlay exposure was {cite('exposure', overlay['exposure'])} and cost drag was "
        f"{cite('cost_drag_bps_yr', overlay['cost_drag_bps_yr'])}. "
        f"{tradeoff} A single synthetic seed can come out either way. "
        "It is not evidence that the overlay should be adopted, and it is not a recommendation to change the reserve sleeve."
    )
    n_alerts = highlights["alert_count"]
    first = highlights["first_alert"]
    if first:
        alert_note = (
            f"There were {n_alerts} EMA direction alerts. The first moved from {cite('from', first['from'])} "
            f"to {cite('to', first['to'])} ({cite('crossed', first['crossed'])}) with "
            f"{cite('score', first['score'])} against {cite('threshold', first['threshold'])}. "
            "Each alert is a change in a research filter. The next step a person might take is to read "
            "the score, the two averages, and the config hash, and to ignore any urge to treat the word "
            "\"crossed\" as an instruction. No order was placed."
        )
    else:
        alert_note = "No EMA direction alert fired on this path. Absence of an alert is not an all-clear."
    period_note = (
        f"The input-cost dominant period came back as {cite('value', highlights['dominant_period'])} bars. "
        "Someone planning purchases might use a cycle estimate as context for how lumpy a synthetic cost "
        "index looked. This estimate looked at the whole sample, so it is hindsight on fictional data. "
        "It does not say when to buy inputs."
    )
    return [cash_note, dd_note, beta_note, overlay_note, alert_note, period_note]
