# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Plain-language paragraphs that quote CLI JSON values."""

from __future__ import annotations

from riaguard_sims.formatutil import cite, day, money, pct


def narrate_offline(response: dict) -> str:
    result = response["result"]
    frame = result["frame"]
    return (
        "The driver asked data.fetch with allow_network set to false. "
        f"The CLI answered with {cite('source', result['source'])} and a frame of "
        f"{len(frame['close'])} bars. The contract uses that source string when the "
        "socket stays closed, and the frame is the library's own synthetic fallback, "
        "not a market download. The rest of this simulation uses the seeded series "
        "below, which are also generated inside riaguard."
    )


def narrate_prices(label: str, spec: dict, response: dict, notional: float | None = None) -> str:
    result = response["result"]
    closes = result["close"]
    first, last = closes[0], closes[-1]
    change = last / first - 1.0
    text = (
        f"riaguard built the {label} with data.synthetic_prices. "
        f"The request fixed seed {spec['seed']}, {spec['n']} bars, "
        f"mu {spec['mu']}, sigma {spec['sigma']}, cycle_period {spec['cycle_period']}, "
        f"cycle_amp {spec['cycle_amp']}, starting {spec['start']}. "
        "Those are the only inputs. Nothing was read from a market feed.\n\n"
        f"The response runs from {day(result['index'][0])} to {day(result['index'][-1])}, "
        f"{len(closes)} closes. The first close is {cite('close[0]', first)} and the last "
        f"close is {cite('close[-1]', last)}. Last divided by first, minus one, is {pct(change)}. "
        "That ratio is arithmetic on the closes the CLI returned."
    )
    if notional is not None:
        ending = notional * last / first
        text += (
            f"\n\nThe scenario assigns a starting notional of {money(notional)} to this sleeve. "
            f"Scaling the CLI index so the first close matches that notional puts the ending "
            f"level at {money(ending)}."
        )
    return text


def narrate_quality(label: str, response: dict) -> str:
    result = response["result"]
    unexpected = result.get("unexpected_sessions") or []
    missing = result.get("missing_sessions") or []
    bad = result.get("suspect_bad_ticks") or []
    sample = ", ".join(unexpected[:5]) if unexpected else "none"
    return (
        f"quality.check_bars read the {label} bars and reported "
        f"{cite('rows', result['rows'])}, {cite('ok', result['ok'])}, "
        f"{cite('duplicate_timestamps', result['duplicate_timestamps'])}, "
        f"{cite('non_monotonic', result['non_monotonic'])}, "
        f"{cite('nan_rows', result['nan_rows'])}, "
        f"{cite('non_positive_price', result['non_positive_price'])}, "
        f"{cite('ohlc_inconsistent', result['ohlc_inconsistent'])}, and "
        f"{cite('negative_volume', result['negative_volume'])}. "
        f"It flagged {len(bad)} suspect bad ticks, {len(missing)} missing sessions, and "
        f"{len(unexpected)} unexpected sessions"
        + (f" (first dates: {sample})" if unexpected else "")
        + ". A synthetic business-day calendar still includes weekday exchange holidays, "
        "and the checker treats those dates as unexpected. That is the calendar, not a "
        "broken print. ok is about duplicates, order, missing numbers, non-positive prices, "
        "and OHLC consistency."
    )


def narrate_summary(label: str, response: dict) -> str:
    result = response["result"]
    keys = ["CAGR", "vol", "Sharpe", "Sortino", "Calmar", "maxDD", "maxDD_bars", "hit_rate", "PSR0"]
    keys += [key for key in ("turnover", "exposure", "cost_drag_bps_yr") if key in result]
    bits = ", ".join(cite(key, result[key]) for key in keys)
    position_note = (
        " hit_rate here is the share of bars with a positive return while a position was on."
        if "exposure" in result
        else " hit_rate here is the share of bars with a positive return. No position series was sent, so this is not a traded hit rate."
    )
    return (
        f"metrics.summary on the {label} reported {bits}. "
        f"In percent, CAGR is {pct(result['CAGR'])}, vol is {pct(result['vol'])}, and "
        f"maxDD is {pct(result['maxDD'])}. "
        "CAGR is the compounded growth of this series, scaled to a year of 252 bars. "
        "vol is the annualised standard deviation. Sharpe divides average excess return "
        "by that volatility. Sortino uses downside deviation instead. Calmar divides CAGR "
        "by the absolute max drawdown. maxDD is the deepest peak-to-trough loss of the "
        "equity curve built from these returns, and maxDD_bars is the longest stretch spent "
        f"below a prior high. PSR0 is the probabilistic Sharpe ratio against a zero benchmark."
        f"{position_note} "
        "The figures describe this synthetic path. They are not a forecast and not a target."
    )


def narrate_drawdown(label: str, response: dict, index: list[str]) -> str:
    values = response["result"]["values"]
    worst = min(v for v in values if v is not None)
    at = values.index(worst)
    return (
        f"metrics.drawdown on the {label} returned one number per bar. "
        f"The lowest value is {cite('drawdown', worst)} on {day(index[at])}, which is {pct(worst)}. "
        "Each value is that bar's equity divided by the running peak, minus one. "
        "A later recovery does not erase the trough already recorded."
    )


def narrate_equity(label: str, response: dict) -> str:
    values = response["result"]["values"]
    return (
        f"metrics.equity_curve on the {label} starts at {cite('equity[0]', values[0])} and "
        f"ends at {cite(f'equity[{len(values) - 1}]', values[-1])}. "
        "The curve compounds one plus each return. An ending value of 1.10 would mean the "
        "series grew 10 percent over the whole window, before any separate dollar withdrawal "
        "the driver applies outside this call."
    )


def narrate_duration(label: str, response: dict) -> str:
    value = response["result"]["value"]
    months = value / 21.0
    return (
        f"metrics.max_drawdown_duration on the {label} returned {cite('value', value)}. "
        f"That is the longest run of bars spent below a previous equity high. "
        f"Dividing by 21 bars, a rough month of weekdays, is about {months:.1f} months. "
        "The division is a reading aid in this driver, not a field the CLI returns."
    )


def narrate_ai(response: dict) -> str:
    result = response["result"]
    return (
        "ai.status reported "
        f"{cite('enabled', result['enabled'])} and {cite('engine', result['engine'])}. "
        "The driver forces RIAGUARD_AI off for the subprocess, so the model explainer stays "
        "disabled and this write-up uses the numeric alerts only. Analysis calls do not "
        "depend on that switch."
    )


def quote_alert(alert: dict) -> str:
    features = alert.get("features") or {}
    feature_bits = ", ".join(cite(key, features[key]) for key in sorted(features))
    return (
        f"On {alert['ts']} the {alert['signal']} alert for {alert['symbol']} recorded "
        f"{cite('event', alert['event'])}, {cite('from', alert['from'])}, "
        f"{cite('to', alert['to'])}, {cite('crossed', alert['crossed'])}, "
        f"{cite('score', alert['score'])}, {cite('threshold', alert['threshold'])}. "
        f"Features at that bar: {feature_bits}. "
        f"The config hash on the alert is {cite('config_hash', alert['config_hash'])}. "
        f"The alert's own disclaimer is: \"{alert['disclaimer']}\""
    )
