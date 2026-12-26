# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Example B: Calmar vs Sharpe walk-forward, PBO, DSR, and neighborhood checks."""

from __future__ import annotations

import math

from riaguard_sims.client import EngineClient
from riaguard_sims.validation import cliops
from riaguard_sims.validation.archive import load_archive, load_prereg
from riaguard_sims.validation.local_metrics import calmar as local_calmar
from riaguard_sims.validation.local_metrics import sharpe as local_sharpe


def _candidate_label(candidate: dict) -> str:
    return cliops.label_of(candidate)


def _slice(values: list, start: int, end: int) -> list:
    return values[start:end]


def _finite(value: float | None) -> float:
    if value is None or (isinstance(value, float) and not math.isfinite(value)):
        return float("-inf")
    return float(value)


def _score_candidates(
    client: EngineClient,
    close: list[float],
    index: list[str],
    candidates: list[dict],
    costs: dict,
    delay: int,
) -> dict:
    rows = {}
    jobs_ready = []
    for candidate in candidates:
        label = _candidate_label(candidate)
        sim = cliops.run_signal(
            client,
            close,
            index,
            {"name": candidate["name"], "params": candidate["params"]},
            costs,
            delay=delay,
        )
        cache = getattr(_score_candidates, "_target_cache", {})
        if label not in cache:
            direction = cliops.signal(client, candidate["name"], candidate["params"], close, index)["direction"]
            cache[label] = cliops.target_from_direction(client, direction, mode="long_flat")
            _score_candidates._target_cache = cache
        target = cache[label]
        rows[label] = {
            "candidate": candidate,
            "returns": sim["returns"],
            "target": target,
            "equity": sim["equity"],
        }
        jobs_ready.append(label)
    return rows


def _window_stats(client: EngineClient, returns: list[float]) -> dict:
    return cliops.summary(client, returns)


def _pick(stats_by_label: dict, metric: str) -> str:
    return max(stats_by_label, key=lambda label: _finite(stats_by_label[label].get(metric)))


def _calmar_walk_forward(
    client: EngineClient,
    close: list[float],
    index: list[str],
    candidate_rows: dict,
    train: int,
    test: int,
    gap: int,
    delay: int,
    costs: dict,
) -> dict:
    folds = cliops.splits_walk_forward(client, len(close), train, test, gap)
    labels = list(candidate_rows)
    stitched = [0.0] * len(close)
    chosen = []
    for fold in folds:
        train_idx = fold["train"]
        test_idx = fold["test"]
        scores = {}
        for label in labels:
            train_rets = [candidate_rows[label]["returns"][i] for i in train_idx]
            scores[label] = local_calmar(train_rets)
        best = max(labels, key=lambda label: _finite(scores[label]))
        te0 = test_idx[0]
        te1 = test_idx[-1]
        lo = max(te0 - delay, 0)
        hi = te1 - delay + 1
        source = candidate_rows[best]["target"]
        for i in range(lo, min(hi, len(stitched))):
            stitched[i] = float(source[i])
        chosen.append(
            {
                "test_start": index[te0][:10],
                "test_end": index[te1][:10],
                "chosen": best,
                "train_score": scores[best],
            }
        )
    sim = cliops.simulate(client, close, index, stitched, costs, delay=delay, name=f"calmar_wf_gap{gap}")
    first = folds[0]["test"][0] if folds else 0
    last = folds[-1]["test"][-1] if folds else -1
    return {
        "returns": sim["returns"][first : last + 1],
        "index": sim["index"][first : last + 1],
        "chosen": chosen,
        "first": first,
        "last": last,
        "full_returns": sim["returns"],
    }


def _align_wf_to_window(wf: dict, window_index: list[str]) -> list[float]:
    by_stamp = {stamp: ret for stamp, ret in zip(wf["index"], wf["returns"])}
    out = []
    for stamp in window_index:
        out.append(float(by_stamp.get(stamp, 0.0)))
    return out


def run_example_b(client: EngineClient) -> dict:
    prereg = load_prereg()
    spec = prereg["example_b"]
    archive = load_archive()
    delay = prereg["delay_bars"]
    n = spec["warmup_bars"] + spec["selection_bars"] + spec["holdout_bars"]
    frame = cliops.synthetic_prices(
        client,
        {"n": n, "seed": spec["seed"], "mu": spec["mu"], "sigma": spec["sigma"], "start": spec["start"]},
    )
    close = frame["close"]
    index = frame["index"]
    sel_lo = spec["warmup_bars"]
    sel_hi = sel_lo + spec["selection_bars"]
    ho_lo = sel_hi
    ho_hi = ho_lo + spec["holdout_bars"]
    selection_index = index[sel_lo:sel_hi]
    holdout_index = index[ho_lo:ho_hi]

    costs_1x = cliops.scaled_costs(prereg["costs_1x"], 1.0)
    costs_2x = cliops.scaled_costs(prereg["costs_1x"], 2.0)
    candidates = spec["dsp_candidates"]
    _score_candidates._target_cache = {}
    rows_1x = _score_candidates(client, close, index, candidates, costs_1x, delay)
    rows_2x = _score_candidates(client, close, index, candidates, costs_2x, delay)

    selection_stats = {}
    holdout_stats = {}
    selection_stats_2x = {}
    selection_sharpes = []
    pbo_columns = {label: [] for label in rows_1x}
    for label, row in rows_1x.items():
        sel_rets = _slice(row["returns"], sel_lo, sel_hi)
        ho_rets = _slice(row["returns"], ho_lo, ho_hi)
        selection_stats[label] = _window_stats(client, sel_rets)
        holdout_stats[label] = _window_stats(client, ho_rets)
        selection_sharpes.append(local_sharpe(sel_rets) / math.sqrt(252))
        pbo_columns[label] = sel_rets
        selection_stats_2x[label] = _window_stats(client, _slice(rows_2x[label]["returns"], sel_lo, sel_hi))

    sharpe_winner = _pick(selection_stats, "Sharpe")
    calmar_winner = _pick(selection_stats, "Calmar")
    sharpe_winner_2x = _pick(selection_stats_2x, "Sharpe")
    calmar_winner_2x = _pick(selection_stats_2x, "Calmar")

    pbo_rows = []
    labels = list(rows_1x)
    for t in range(spec["selection_bars"]):
        pbo_rows.append([pbo_columns[label][t] for label in labels])
    pbo = cliops.pbo(client, pbo_rows, n_splits=spec["pbo_splits"])

    wf = {}
    for gap in spec["gaps"]:
        sharpe_wf = cliops.walk_forward(
            client,
            close,
            index,
            candidates,
            costs_1x,
            train=spec["train"],
            test=spec["test"],
            gap=gap,
            delay=delay,
            name=f"sharpe_wf_gap{gap}",
        )
        calmar_wf = _calmar_walk_forward(
            client, close, index, rows_1x, spec["train"], spec["test"], gap, delay, costs_1x
        )
        sharpe_block = {
            "index": sharpe_wf["index"],
            "returns": sharpe_wf["returns"],
            "chosen": sharpe_wf.get("chosen", []),
        }
        for window_name, stamps in (("selection", selection_index), ("holdout", holdout_index)):
            rets = _align_wf_to_window(sharpe_block, stamps)
            wf.setdefault(f"sharpe_gap{gap}", {})[window_name] = {
                "stats": _window_stats(client, rets),
                "returns": rets,
            }
            rets_c = _align_wf_to_window(calmar_wf, stamps)
            wf.setdefault(f"calmar_gap{gap}", {})[window_name] = {
                "stats": _window_stats(client, rets_c),
                "returns": rets_c,
            }
        wf[f"sharpe_gap{gap}"]["chosen"] = sharpe_block["chosen"]
        wf[f"calmar_gap{gap}"]["chosen"] = calmar_wf["chosen"]

    holdout_sharpe_wf = wf["sharpe_gap0"]["holdout"]["returns"]
    holdout_calmar_wf = wf["calmar_gap0"]["holdout"]["returns"]
    dsr_sharpe = cliops.dsr(client, holdout_sharpe_wf, spec["dsr_trials"], selection_sharpes)
    dsr_calmar = cliops.dsr(client, holdout_calmar_wf, spec["dsr_trials"], selection_sharpes)

    neighborhood = []
    holdout_calmars = []
    for label in labels:
        neighborhood.append(
            {
                "label": label,
                "selection_winner_sharpe": label == sharpe_winner,
                "selection_winner_calmar": label == calmar_winner,
                "selection": selection_stats[label],
                "holdout": holdout_stats[label],
                "selection_2x": selection_stats_2x[label],
            }
        )
        holdout_calmars.append((holdout_stats[label]["Calmar"], label))
    holdout_calmars.sort(reverse=True)
    winner_holdout_rank = next(i for i, (_score, label) in enumerate(holdout_calmars, start=1) if label == calmar_winner)

    purged = cliops.purged_kfold(client, spec["selection_bars"], k=5, embargo=21)
    causal = cliops.assert_causal(client, close, "ema_cross", [50, 150])

    # Drop bulky return series from candidate tables; keep walk-forward window returns for DSR repeatability only as stats.
    published_wf = {}
    for key, block in wf.items():
        published_wf[key] = {
            "selection": block["selection"]["stats"],
            "holdout": block["holdout"]["stats"],
            "chosen": block["chosen"],
        }

    return {
        "empirical": {
            "source": archive["source"],
            "windows": archive["windows"],
            "walk_forward": archive["part2"]["walk_forward"],
            "pbo": archive["part2"]["pbo"],
            "dsr": archive["part2"]["dsr"],
            "neighborhood": archive["part2"]["neighborhood"],
            "verdict": archive["part2"]["verdict"],
            "headline": archive["headline"],
        },
        "synthetic": {
            "seed": spec["seed"],
            "n_bars": n,
            "selection_bars": spec["selection_bars"],
            "holdout_bars": spec["holdout_bars"],
            "sharpe_winner": sharpe_winner,
            "calmar_winner": calmar_winner,
            "sharpe_winner_2x": sharpe_winner_2x,
            "calmar_winner_2x": calmar_winner_2x,
            "cost_stress_changed_sharpe_winner": sharpe_winner != sharpe_winner_2x,
            "cost_stress_changed_calmar_winner": calmar_winner != calmar_winner_2x,
            "selection_stats": selection_stats,
            "holdout_stats": holdout_stats,
            "selection_stats_2x": selection_stats_2x,
            "walk_forward": published_wf,
            "pbo": pbo,
            "dsr": {"sharpe_gap0": dsr_sharpe, "calmar_gap0": dsr_calmar, "gate": spec["dsr_gate"]},
            "neighborhood": neighborhood,
            "calmar_winner_holdout_rank": winner_holdout_rank,
            "n_candidates": len(labels),
            "purged_kfold_folds": len(purged),
            "causal_ema_50_150": causal,
        },
        "curves": {
            "selection_index": selection_index,
            "holdout_index": holdout_index,
            "sharpe_gap0_selection": cliops.equity_curve(client, wf["sharpe_gap0"]["selection"]["returns"]),
            "calmar_gap0_selection": cliops.equity_curve(client, wf["calmar_gap0"]["selection"]["returns"]),
            "sharpe_gap0_holdout": cliops.equity_curve(client, wf["sharpe_gap0"]["holdout"]["returns"]),
            "calmar_gap0_holdout": cliops.equity_curve(client, wf["calmar_gap0"]["holdout"]["returns"]),
        },
    }
