# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Fictional retiree simulation. Prices are synthetic CLI output. Withdrawals are driver bookkeeping."""

from __future__ import annotations

import math
from datetime import date, timedelta

from riaguard_sims.client import EngineClient
from riaguard_sims.formatutil import cite, day, money, pct
from riaguard_sims.narrate import narrate_ai, narrate_prices, narrate_quality, narrate_summary, quote_alert
from riaguard_sims.portfolio import apply_withdrawal, reverse_returns, simple_returns, stitch_regimes
from riaguard_sims.scenarios import DISCLAIMER, load_spec
from riaguard_sims.session import ScenarioResult, Session


def _bars(frame: dict) -> dict:
    return {key: frame[key] for key in ("index", "open", "high", "low", "close", "volume")}


def _next_start(index: list[str]) -> str:
    return (date.fromisoformat(day(index[-1])) + timedelta(days=1)).isoformat()


def run(client: EngineClient) -> ScenarioResult:
    spec = load_spec("retiree")
    plan = spec["planning"]
    costs = spec["costs"]
    ses = Session(client)
    ctx: dict = {}

    calm_spec = dict(spec["regimes"]["calm"])
    calm = ses.call(
        "calm_prices",
        "Synthetic calm regime",
        "The first half of the fictional portfolio is a seeded path with a small positive drift and modest volatility. It is generated inside riaguard, not taken from a market.",
        "data.synthetic_prices",
        calm_spec,
        lambda resp: narrate_prices("calm regime", calm_spec, resp),
    )
    ctx["calm"] = calm["result"]

    stress_spec = dict(spec["regimes"]["stress"])
    stress_spec["start"] = _next_start(ctx["calm"]["index"])
    stress = ses.call(
        "stress_prices",
        "Synthetic stressed regime",
        "The second half uses a different seed, a negative drift, and a wider volatility. Its start date is the day after the calm series ends, so the stitched calendar keeps moving forward. The file's other stress parameters stay fixed.",
        "data.synthetic_prices",
        stress_spec,
        lambda resp: narrate_prices("stressed regime", stress_spec, resp),
    )
    ctx["stress"] = stress["result"]
    ctx["stress_spec"] = stress_spec

    for key, label in (("calm", "calm-regime"), ("stress", "stressed-regime")):
        ses.call(
            f"{key}_quality",
            f"Quality check on the {label} bars",
            "Each regime is checked on its own before the driver stitches them. A stitch should not hide a bad bar.",
            "quality.check_bars",
            _bars(ctx[key]),
            lambda resp, label=label: narrate_quality(label, resp),
        )

    closes, index, market_returns = stitch_regimes(
        ctx["calm"]["close"],
        ctx["calm"]["index"],
        ctx["stress"]["close"],
        ctx["stress"]["index"],
    )
    ctx["closes"] = closes
    ctx["index"] = index
    ctx["market_returns"] = market_returns
    ctx["stress_at"] = len(ctx["calm"]["close"])
    per_bar = plan["annual_withdrawal"] / plan["periods_per_year"]
    ctx["per_bar"] = per_bar

    chrono = apply_withdrawal(market_returns, plan["start_value"], per_bar)
    reversed_book = apply_withdrawal(reverse_returns(market_returns), plan["start_value"], per_bar)
    ctx["chrono"] = chrono
    ctx["reversed"] = reversed_book

    ses.call(
        "market_summary",
        "Metrics before any withdrawal",
        "These are the stitched synthetic market returns, with no dollars taken out. They are the baseline the withdrawal paths are compared with.",
        "metrics.summary",
        {"returns": market_returns, "periods_per_year": plan["periods_per_year"]},
        lambda resp: _prefix_stitch(ctx) + narrate_summary("stitched market returns, with no withdrawal", resp),
    )
    withdrawal_summary = ses.call(
        "withdrawal_summary",
        "Metrics with the withdrawal in calendar order",
        "The driver applies a fixed dollar withdrawal after each bar's market return, then asks riaguard for metrics on those withdrawal-adjusted returns. The dollar balance is bookkeeping in this driver. The Sharpe, drawdown, and related fields come from the CLI.",
        "metrics.summary",
        {"returns": chrono["net_returns"], "periods_per_year": plan["periods_per_year"]},
        lambda resp: _with_book("calendar-order withdrawal", chrono, resp),
    )
    reversed_summary = ses.call(
        "reversed_summary",
        "Metrics with the same returns reversed",
        "Sequence risk is the same multiset of returns in the opposite order, with the same dollar withdrawal. Only the order changes. The driver reverses the series and riaguard scores the result.",
        "metrics.summary",
        {"returns": reversed_book["net_returns"], "periods_per_year": plan["periods_per_year"]},
        lambda resp: _with_book("reversed-order withdrawal", reversed_book, resp),
    )
    ses.call(
        "withdrawal_drawdown",
        "Drawdown path while withdrawing in calendar order",
        "The summary's maxDD is one number. The drawdown series shows how deep the withdrawal-adjusted equity sat, bar by bar, on the calendar-order path.",
        "metrics.drawdown",
        {"returns": chrono["net_returns"]},
        lambda resp: _narrate_drawdown("calendar-order withdrawal", resp, index),
    )
    ses.call(
        "reversed_drawdown",
        "Drawdown path while withdrawing in reverse order",
        "The same drawdown op on the reversed path shows whether the worst trough depended on the order of the returns.",
        "metrics.drawdown",
        {"returns": reversed_book["net_returns"]},
        lambda resp: _narrate_drawdown("reversed-order withdrawal", resp, [f"bar {i}" for i in range(len(reversed_book["net_returns"]))]),
    )

    log_price = [math.log(c) for c in closes]
    trend = ses.call(
        "trend",
        "Regime slope of the stitched portfolio",
        "A causal Kalman trend on the log of the stitched index describes when the fictional portfolio's level was rising or falling. The stressed regime begins at a known bar, so a reader can see whether the slope turned down there.",
        "streaming.kalman_trend",
        {"values": log_price, "q_level": 1e-4, "q_slope": 1e-6, "r": 1e-2},
        lambda resp: _narrate_trend(resp, ctx),
    )
    zscore = ses.call(
        "zscore",
        "Unusual market moves around the regime change",
        "A rolling z-score on the stitched market returns, before withdrawals, flags bars that were extreme versus their own recent window.",
        "streaming.rolling_zscore",
        {"values": market_returns, "n": spec["zscore_window"]},
        lambda resp: _narrate_zscore(resp, ctx, spec["zscore_window"], spec["zscore_flag"]),
    )

    kalman = spec["signals"]["kalman"]
    alerts = ses.call(
        "alerts",
        "Alerts when the Kalman slope changed sign",
        "kalman_slope scores the estimated per-bar slope of log price. explain.alerts records each change in the sign of that slope. A sign change is the regime shift this scenario is built to show. The alert is not an order.",
        "explain.alerts",
        {
            "symbol": "PORTFOLIO",
            "close": closes,
            "index": index,
            "signal": {"name": kalman["name"], "params": list(kalman["params"])},
            "lookback_inputs": 5,
        },
        lambda resp: _narrate_alerts(resp, ctx),
    )
    hash_config = alerts["result"]["alerts"][0]["config"] if alerts["result"]["alerts"] else {
        "signal": {"name": kalman["name"], "params": list(kalman["params"]), "threshold": 0.0, "kind": "dsp"}
    }
    ses.call(
        "config_hash",
        "Hash of the slope-alert config",
        "Re-hashing the config stored on the first alert checks that the hash travels with the record.",
        "explain.config_hash",
        {"config": hash_config},
        lambda resp: _narrate_hash(resp, alerts),
    )

    hold = ses.call(
        "hold_backtest",
        "Hypothetical buy-and-hold",
        "engine.run with buy-and-hold stays invested in the stitched synthetic index, charging the scenario's costs and waiting one bar before the position earns a return.",
        "engine.run",
        _engine_args(ctx, {"name": "buy_and_hold", "params": []}, "long_only", costs, {"method": "unit", "max_leverage": 1.0, "periods_per_year": 252}),
        lambda resp: _narrate_engine(resp, "buy-and-hold"),
    )
    vol_sizing = {
        "method": "vol_target",
        "target_vol": plan["vol_target"],
        "vol_span": 40,
        "max_leverage": 1.0,
        "periods_per_year": 252,
    }
    vol = ses.call(
        "vol_backtest",
        "Hypothetical volatility-targeted holding",
        "The same buy-and-hold direction, scaled so recent realised volatility points at the scenario's vol target and never above 1. When volatility rises, the hypothetical position gets smaller. This is a research sizing rule, not a product recommendation.",
        "engine.run",
        _engine_args(ctx, {"name": "buy_and_hold", "params": []}, "long_only", costs, vol_sizing),
        lambda resp: _narrate_engine(resp, "volatility-targeted holding"),
    )
    overlay = spec["signals"]["overlay"]
    ema = ses.call(
        "ema_backtest",
        "Hypothetical long-flat EMA overlay",
        "A third research path holds the stitched index only when a fast EMA is above a slow EMA. It is here so a later overfitting check has more than one rule to compare. It is not a suggested allocation.",
        "engine.run",
        _engine_args(ctx, {"name": overlay["name"], "params": list(overlay["params"])}, "long_flat", costs, {"method": "unit", "max_leverage": 1.0, "periods_per_year": 252}),
        lambda resp: _narrate_engine(resp, "long-flat EMA overlay"),
    )

    hold_book = apply_withdrawal(hold["result"]["returns"], plan["start_value"], per_bar)
    vol_book = apply_withdrawal(vol["result"]["returns"], plan["start_value"], per_bar)
    ctx["hold_book"] = hold_book
    ctx["vol_book"] = vol_book
    hold_w = ses.call(
        "withdrawal_on_hold",
        "Withdrawal applied to the buy-and-hold simulation",
        "The engine's returns already include simulated costs. The driver then takes the same dollar withdrawal out of a balance that follows those returns, and riaguard scores that combined path.",
        "metrics.summary",
        {"returns": hold_book["net_returns"], "periods_per_year": plan["periods_per_year"]},
        lambda resp: _with_book("buy-and-hold after the withdrawal", hold_book, resp),
    )
    vol_w = ses.call(
        "withdrawal_on_vol",
        "Withdrawal applied to the vol-targeted simulation",
        "Same withdrawal, applied to the volatility-targeted hypothetical returns, so the comparison is about sizing under a fixed payout rather than about a different spending rule.",
        "metrics.summary",
        {"returns": vol_book["net_returns"], "periods_per_year": plan["periods_per_year"]},
        lambda resp: _with_book("vol-targeted holding after the withdrawal", vol_book, resp),
    )

    wf = ses.call(
        "walk_forward",
        "Walk-forward choice among three EMA filters",
        "engine.walk_forward scores a few EMA settings on a past training window and holds the winner on the next test window. The score is in-sample research on this synthetic series. Changing the winner from fold to fold is a sign the ranking was unstable.",
        "engine.walk_forward",
        {
            "close": closes,
            "index": index,
            "candidates": spec["signals"]["walk_forward"],
            "train": spec["signals"]["train"],
            "test": spec["signals"]["test"],
            "mode": "long_flat",
            "costs": costs,
            "sizing": {"method": "unit", "max_leverage": 1.0, "periods_per_year": 252},
            "delay": 1,
            "name": "ema_walk_forward",
        },
        lambda resp: _narrate_walk(resp),
    )

    columns = [hold["result"]["returns"], ema["result"]["returns"], vol["result"]["returns"]]
    width = min(len(col) for col in columns)
    rows = [[col[i] for col in columns] for i in range(width)]
    pbo = ses.call(
        "pbo",
        "Probability of backtest overfitting",
        "metrics.pbo asks how often the rule that looked best on one half of the sample ranks below the median on the other half. Three columns go in: buy-and-hold, the EMA overlay, and the vol-targeted holding. A high PBO means the winner did not travel well, even on synthetic data.",
        "metrics.pbo",
        {"rows": rows, "n_splits": 8},
        lambda resp: _narrate_pbo(resp),
    )
    wavelet = ses.call(
        "wavelet",
        "Multiresolution of the stitched returns",
        "wavelet_mra splits the whole return sample into a slow piece and faster detail pieces. It uses the entire window, so it is a hindsight description, not a causal alert.",
        "spectral.wavelet_mra",
        {"values": market_returns, "wavelet": "db4", "level": 3},
        lambda resp: _narrate_wavelet(resp),
    )
    ses.call(
        "causal",
        "Check that the EMA overlay does not peek ahead",
        "engine.assert_causal recomputes the signal on truncated and noise-filled futures. If past outputs move, the signal was using information it would not have had. A passing check supports reading the alerts as causal descriptions.",
        "engine.assert_causal",
        {
            "close": closes,
            "index": index,
            "name": overlay["name"],
            "params": list(overlay["params"]),
            "n_check": 4,
            "seed": 0,
        },
        lambda resp: _narrate_causal(resp),
    )
    ses.call(
        "ai_status",
        "Confirm the model explainer is off",
        "Regime language in this report comes from the Kalman slope and the alerts, not from a language model.",
        "ai.status",
        {},
        narrate_ai,
    )

    highlights = {
        "stress_start_date": day(index[ctx["stress_at"]]),
        "stress_at": ctx["stress_at"],
        "market_ending_multiple": _equity_multiple(market_returns),
        "withdrawal_summary": withdrawal_summary["result"],
        "reversed_summary": reversed_summary["result"],
        "chrono_ending_wealth": chrono["ending_wealth"],
        "reversed_ending_wealth": reversed_book["ending_wealth"],
        "chrono_withdrawn": chrono["withdrawn"],
        "reversed_withdrawn": reversed_book["withdrawn"],
        "chrono_ruin_bar": chrono["ruin_bar"],
        "reversed_ruin_bar": reversed_book["ruin_bar"],
        "last_slope": trend["result"]["slope"][-1],
        "max_z": _max_z(zscore),
        "alert_count": len(alerts["result"]["alerts"]),
        "first_alert": alerts["result"]["alerts"][0] if alerts["result"]["alerts"] else None,
        "stress_alert": _first_stress_alert(alerts, index, ctx["stress_at"]),
        "hold_stats": hold["result"]["stats"],
        "vol_stats": vol["result"]["stats"],
        "hold_withdrawal": hold_w["result"],
        "vol_withdrawal": vol_w["result"],
        "hold_ending_wealth": hold_book["ending_wealth"],
        "vol_ending_wealth": vol_book["ending_wealth"],
        "walk_forward_stats": wf["result"]["stats"],
        "walk_forward_chosen": wf["result"]["chosen"],
        "pbo": pbo["result"],
        "wavelet_variances": _component_variances(wavelet),
    }
    return ScenarioResult(
        scenario_id="retiree",
        title=spec["title"],
        persona=spec["persona"],
        engine_name=client.name,
        engine_command=list(client.command),
        disclaimer=DISCLAIMER,
        steps=ses.steps,
        considerations=_considerations(highlights, plan),
        highlights=highlights,
        planning=plan,
    )


def _engine_args(ctx: dict, signal: dict, mode: str, costs: dict, sizing: dict) -> dict:
    return {
        "close": ctx["closes"],
        "index": ctx["index"],
        "signal": signal,
        "mode": mode,
        "costs": costs,
        "sizing": sizing,
        "delay": 1,
    }


def _prefix_stitch(ctx: dict) -> str:
    at = ctx["stress_at"]
    return (
        f"The driver stitched {len(ctx['calm']['close'])} calm closes to the stressed closes "
        f"after scaling the stressed path so it starts at the last calm close. "
        f"The first stressed bar kept in the stitch is {day(ctx['index'][at])} "
        f"(bar {at}), close {cite('close', ctx['closes'][at])}. "
        "The market-return series below is the close-to-close change of that stitch, with a leading 0. "
        "No withdrawal has been applied yet.\n\n"
    )


def _with_book(label: str, book: dict, response: dict) -> str:
    ruin = book["ruin_bar"]
    ending = (
        f"The balance reached zero at bar {ruin}."
        if ruin is not None
        else "The balance stayed above zero on every bar."
    )
    return (
        narrate_summary(label, response)
        + " The returns sent to that call are not the raw market returns. "
        + f"The driver started from {money(book['start_dollars'])}, applied each market or strategy "
        + f"return, then withdrew {money(book['withdrawal_per_bar'])} when the balance could pay it. "
        + f"Total withdrawn was {money(book['withdrawn'])}. Ending balance was {money(book['ending_wealth'])}. "
        + ending
        + " Those dollar figures are this driver's arithmetic. The CAGR, Sharpe, maxDD, and the other "
        + "named fields above are what the CLI returned for the withdrawal-adjusted return series."
    )


def _narrate_drawdown(label: str, response: dict, labels: list[str]) -> str:
    values = response["result"]["values"]
    worst = min(value for value in values if value is not None)
    at = values.index(worst)
    return (
        f"metrics.drawdown on the {label} path bottomed at {cite('drawdown', worst)} "
        f"({pct(worst)}) at {labels[at]}. "
        "That is the withdrawal-adjusted equity divided by its running peak, minus one, at the worst bar."
    )


def _narrate_trend(response: dict, ctx: dict) -> str:
    slope = response["result"]["slope"]
    level = response["result"]["level"]
    at = ctx["stress_at"]
    index = ctx["index"]
    warmup = 20
    negative_before = sum(1 for value in slope[warmup:at] if value < 0)
    negative_after = sum(1 for value in slope[at:] if value < 0)
    span_before = max(at - warmup, 1)
    span_after = max(len(slope) - at, 1)
    return (
        "streaming.kalman_trend on the log of the stitched index returned a level and a slope per bar. "
        f"At the start of the stressed regime ({day(index[at])}) the slope is {cite('slope', slope[at])} "
        f"and the level is {cite('level', level[at])}. "
        f"On the last bar the slope is {cite('slope', slope[-1])} and the level is {cite('level', level[-1])}. "
        f"After a {warmup}-bar warmup, the slope is negative on {negative_before} of {span_before} calm-regime "
        f"bars ({negative_before / span_before:.0%}) and on {negative_after} of {span_after} stressed bars "
        f"({negative_after / span_after:.0%}). "
        "A higher share of negative slopes in the second half is the filter's way of saying the "
        "stressed synthetic regime spent more time drifting down. The slope is an estimate from past "
        "and current bars only. It does not say the next year will repeat the stress."
    )


def _narrate_zscore(response: dict, ctx: dict, window: int, flag: float) -> str:
    values = response["result"]["values"]
    index = ctx["index"]
    returns = ctx["market_returns"]
    at = ctx["stress_at"]
    flagged = []
    finite = []
    for i, value in enumerate(values):
        if value is None:
            continue
        finite.append((abs(value), i, value))
        if abs(value) >= flag:
            flagged.append(i)
    finite.sort(reverse=True)
    bits = []
    for _, i, value in finite[:3]:
        where = "stressed regime" if i >= at else "calm regime"
        bits.append(
            f"{day(index[i])} ({where}) z {cite('z', value)} on market return {cite('return', returns[i])} ({pct(returns[i])})"
        )
    in_stress = sum(1 for i in flagged if i >= at)
    return (
        f"streaming.rolling_zscore used a window of {window} bars. "
        f"{len(flagged)} bars reached absolute z of {flag} or more, {in_stress} of them on or after the stressed regime began. "
        f"The largest readings were: {'; '.join(bits) if bits else 'none'}. "
        "Those bars were unusual relative to the recent window. They are not instructions to change the withdrawal."
    )


def _narrate_alerts(response: dict, ctx: dict) -> str:
    alerts = response["result"]["alerts"]
    if not alerts:
        return "explain.alerts returned no slope sign changes on this path."
    at = ctx["stress_at"]
    stress_day = day(ctx["index"][at])
    in_stress = [row for row in alerts if row["ts"][:10] >= stress_day]
    chosen = [alerts[0]]
    if in_stress and in_stress[0] not in chosen:
        chosen.append(in_stress[0])
    if alerts[-1] not in chosen:
        chosen.append(alerts[-1])
    downs = sum(1 for row in alerts if row["crossed"] == "down")
    ups = sum(1 for row in alerts if row["crossed"] == "up")
    quoted = "\n\n".join(quote_alert(row) for row in chosen)
    return (
        f"explain.alerts returned {len(alerts)} slope sign changes on symbol PORTFOLIO "
        f"({ups} up, {downs} down). {len(in_stress)} of them are dated on or after {stress_day}, "
        "the first bar of the stressed regime. A down-cross means the estimated slope moved from "
        "non-negative to negative, which is the filter calling a shift from rising or flat to falling. "
        "The threshold on this signal is zero because the score is the slope itself.\n\n"
        + quoted
    )


def _narrate_hash(response: dict, alerts_response: dict) -> str:
    digest = response["result"]["config_hash"]
    alerts = alerts_response["result"]["alerts"]
    alert_hash = alerts[0]["config_hash"] if alerts else None
    return (
        f"explain.config_hash returned {cite('config_hash', digest)}. "
        f"The first alert stores {cite('config_hash', alert_hash)}. "
        + ("They match." if digest == alert_hash else "They do not match; compare the config objects in result.json.")
    )


def _narrate_engine(response: dict, label: str) -> str:
    stats = response["result"]["stats"]
    return (
        f"engine.run for the {label} is named {cite('strategy', stats['strategy'])}. "
        f"CLI stats: {cite('CAGR', stats['CAGR'])} ({pct(stats['CAGR'])}), "
        f"{cite('vol', stats['vol'])} ({pct(stats['vol'])}), {cite('Sharpe', stats['Sharpe'])}, "
        f"{cite('maxDD', stats['maxDD'])} ({pct(stats['maxDD'])}), {cite('maxDD_bars', stats['maxDD_bars'])}, "
        f"{cite('exposure', stats['exposure'])}, {cite('turnover', stats['turnover'])}, "
        f"{cite('cost_drag_bps_yr', stats['cost_drag_bps_yr'])}. "
        "These are hypothetical research results on the synthetic stitch. The engine did not place an order."
    )


def _narrate_walk(response: dict) -> str:
    result = response["result"]
    chosen = result["chosen"]
    stats = result["stats"]
    lines = [
        f"engine.walk_forward produced {len(chosen)} test folds. "
        f"On the stitched test bars it reported {cite('CAGR', stats['CAGR'])}, "
        f"{cite('Sharpe', stats['Sharpe'])}, and {cite('maxDD', stats['maxDD'])} ({pct(stats['maxDD'])})."
    ]
    for fold in chosen:
        lines.append(
            f"From {fold['test_start']} to {fold['test_end']} the training score picked "
            f"{cite('chosen', fold['chosen'])} with {cite('train_score', fold['train_score'])}."
        )
    lines.append(
        "The training score is a research Sharpe on past bars of this synthetic series. "
        "A fold's winner is not a fund to buy, and the next fold is allowed to disagree."
    )
    return " ".join(lines)


def _narrate_pbo(response: dict) -> str:
    result = response["result"]
    pbo = result["pbo"]
    reading = (
        "A PBO near 1 means the in-sample winner often landed in the worse half out of sample."
        if pbo >= 0.5
        else "A PBO below one half means the in-sample winner more often stayed above the median out of sample."
    )
    return (
        f"metrics.pbo returned {cite('pbo', pbo)}, {cite('n_combinations', result['n_combinations'])}, "
        f"and {cite('median_logit', result['median_logit'])}. {reading} "
        "Three rules on one synthetic path are a small horse-race. Even a low PBO would not make "
        "any of them a withdrawal plan. The number is a warning about overfitting, not a ranking to implement."
    )


def _narrate_wavelet(response: dict) -> str:
    parts = response["result"]["components"]
    bits = []
    for part in parts:
        values = [v for v in part["values"] if v is not None]
        var = sum(v * v for v in values) / len(values) if values else 0.0
        bits.append(f"{part['name']} variance {var:.6e} (mean of squares of the CLI values)")
    return (
        "spectral.wavelet_mra with wavelet db4 and level 3 returned "
        + ", ".join(cite("name", part["name"]) for part in parts)
        + ". "
        + " ".join(bits)
        + ". The variances are driver arithmetic on the component arrays, so a reader can see which "
        "scale carried more of the synthetic returns. The decomposition sees the whole sample, including "
        "bars that a person living through the calm regime would not have had yet. It is not an alert."
    )


def _narrate_causal(response: dict) -> str:
    return (
        f"engine.assert_causal returned {cite('causal', response['result']['causal'])}. "
        "On the cuts it tried, dropping the future or replacing it with noise left the EMA outputs "
        "at earlier bars unchanged. That supports reading the overlay as a causal calculation on this series. "
        "A passing check is not a promise about any other signal, and it is not investment advice."
    )


def _equity_multiple(returns: list[float]) -> float:
    value = 1.0
    for ret in returns:
        value *= 1.0 + ret
    return value


def _max_z(response: dict) -> float | None:
    values = [v for v in response["result"]["values"] if v is not None]
    if not values:
        return None
    return max(values, key=lambda v: abs(v))


def _first_stress_alert(response: dict, index: list[str], at: int) -> dict | None:
    start = day(index[at])
    for row in response["result"]["alerts"]:
        if row["ts"][:10] >= start:
            return row
    return None


def _component_variances(response: dict) -> dict:
    out = {}
    for part in response["result"]["components"]:
        values = [v for v in part["values"] if v is not None]
        out[part["name"]] = sum(v * v for v in values) / len(values) if values else 0.0
    return out


def _considerations(highlights: dict, plan: dict) -> list[str]:
    chrono_end = highlights["chrono_ending_wealth"]
    rev_end = highlights["reversed_ending_wealth"]
    gap = chrono_end - rev_end
    sequence = (
        f"With a starting {money(plan['start_value'])} and {money(plan['annual_withdrawal'])} a year "
        f"({money(plan['annual_withdrawal'] / plan['periods_per_year'])} a bar), the calendar-order path "
        f"finished at {money(chrono_end)} and the reversed path finished at {money(rev_end)}. "
        f"The difference is {money(gap)}. "
        f"Calendar-order maxDD was {cite('maxDD', highlights['withdrawal_summary']['maxDD'])} "
        f"({pct(highlights['withdrawal_summary']['maxDD'])}); reversed maxDD was "
        f"{cite('maxDD', highlights['reversed_summary']['maxDD'])} "
        f"({pct(highlights['reversed_summary']['maxDD'])}). "
        "Same returns, same withdrawal, different order, different ending balance. That is sequence risk "
        "on this synthetic sample. A person drawing income might ask an adviser how a fixed dollar "
        "withdrawal behaves after a deep loss, including whether a smaller withdrawal following a "
        "drawdown would have changed the path. This tool does not choose a withdrawal and does not move money."
    )
    review = plan["drawdown_review"]
    dd = highlights["withdrawal_summary"]["maxDD"]
    revisit = (
        f"The planning note in this scenario says a drawdown of {cite('drawdown_review', review)} "
        f"is where Jordan wanted to revisit the payout. The calendar-order withdrawal maxDD is "
        f"{cite('maxDD', dd)} ({pct(dd)}). "
        + (
            "The synthetic path reached that note."
            if dd <= review
            else "The synthetic path did not reach that note."
        )
        + " Revisiting a plan is a conversation, not a sale. Ruin flag for the calendar path: "
        + (f"balance hit zero at bar {highlights['chrono_ruin_bar']}." if highlights["chrono_ruin_bar"] is not None else "the balance did not hit zero.")
    )
    slope = highlights["last_slope"]
    regime = (
        f"The stressed regime in this stitch starts on {highlights['stress_start_date']}. "
        f"The last Kalman slope is {cite('slope', slope)}. "
    )
    stress_alert = highlights["stress_alert"]
    if stress_alert:
        regime += (
            f"The first alert on or after that date crossed {cite('crossed', stress_alert['crossed'])} "
            f"from {cite('from', stress_alert['from'])} to {cite('to', stress_alert['to'])} "
            f"with {cite('score', stress_alert['score'])} against {cite('threshold', stress_alert['threshold'])} "
            f"on {stress_alert['ts']}. "
        )
    else:
        regime += "No slope alert fell on or after that date. "
    regime += (
        f"There were {highlights['alert_count']} slope alerts in total. "
        "They describe sign changes of a causal filter on fictional prices. "
        "A reader can use them to see when the estimate flipped, and should not read a flip as a trade."
    )
    hold = highlights["hold_stats"]
    vol = highlights["vol_stats"]
    if vol["maxDD"] > hold["maxDD"]:
        dd_sentence = "On this path the vol-targeted maxDD is milder than buy-and-hold."
    else:
        dd_sentence = "On this path the vol-targeted maxDD is not milder than buy-and-hold."
    if vol["CAGR"] > hold["CAGR"]:
        growth = "Its CAGR is higher than buy-and-hold on this seed."
    elif vol["CAGR"] < hold["CAGR"]:
        growth = "Its CAGR is lower than buy-and-hold on this seed."
    else:
        growth = "Its CAGR matches buy-and-hold on this seed."
    sizing = (
        f"Before withdrawals, buy-and-hold reported maxDD {cite('maxDD', hold['maxDD'])}, "
        f"CAGR {cite('CAGR', hold['CAGR'])}, and Sharpe {cite('Sharpe', hold['Sharpe'])}, while the "
        f"vol-targeted holding reported maxDD {cite('maxDD', vol['maxDD'])}, "
        f"CAGR {cite('CAGR', vol['CAGR'])}, and Sharpe {cite('Sharpe', vol['Sharpe'])}. "
        f"{dd_sentence} {growth} "
        f"After the same dollar withdrawal, ending balances were {money(highlights['hold_ending_wealth'])} "
        f"(buy-and-hold) and {money(highlights['vol_ending_wealth'])} (vol-targeted). "
        f"Withdrawal-path maxDD was {cite('maxDD', highlights['hold_withdrawal']['maxDD'])} and "
        f"{cite('maxDD', highlights['vol_withdrawal']['maxDD'])}. "
        "Those are research observations about sizing on this seed. They are not a recommendation to "
        "target a volatility or to change a real portfolio."
    )
    pbo = highlights["pbo"]
    folds = highlights["walk_forward_chosen"]
    names = sorted({fold["chosen"] for fold in folds})
    if len(names) > 1:
        fold_sentence = "The folds did not all pick the same setting."
    else:
        fold_sentence = "Every fold picked the same setting."
    if pbo["pbo"] >= 0.5:
        pbo_sentence = "PBO is at least one half, so the in-sample winner often landed in the worse half out of sample."
    else:
        pbo_sentence = "PBO is below one half on this small horse-race. That is still one synthetic sample, not a plan."
    overfit = (
        f"Walk-forward used {len(folds)} folds and picked {len(names)} distinct settings ({', '.join(names) if names else 'none'}). "
        f"{fold_sentence} "
        f"metrics.pbo on the three full-sample rules returned {cite('pbo', pbo['pbo'])} over "
        f"{cite('n_combinations', pbo['n_combinations'])} combinations, with "
        f"{cite('median_logit', pbo['median_logit'])}. {pbo_sentence} "
        "The ranking of these research rules is a hypothesis about invented data. "
        "It is not a reason to place an order, and this program cannot place one."
    )
    return [sequence, revisit, regime, sizing, overfit]
