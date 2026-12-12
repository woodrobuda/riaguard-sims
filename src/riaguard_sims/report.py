# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Write the study report: one HTML file, charts, and a results note."""

from __future__ import annotations

import base64
import gzip
import json
from pathlib import Path

from riaguard_sims.charts import save_equity, save_gap_histogram, save_snapshots
from riaguard_sims.rule import RULE_COMMIT

DISCLAIMER = (
    "Not financial advice. This report compares a pre-registered illustration with a baseline "
    "that ignores alerts. It does not place orders and does not recommend a security or a transaction."
)

_PAGE = Path(__file__).with_name("explorer.js").read_text(encoding="utf-8")

_CSS = """
body { margin: 0; font: 15px/1.45 sans-serif; color: #1c1915; background: #f6f3ee; }
main { max-width: 1120px; margin: 0 auto; padding: 24px; }
h1, h2, h3 { font-weight: 600; }
.disclaimer { background: #fff4d6; border: 1px solid #e0c36a; padding: 12px 14px; }
.stamp { font-family: ui-monospace, monospace; font-size: 13px; }
.tabs button, .controls button, select { font: inherit; }
.tabs button { margin-right: 8px; }
.controls { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin: 12px 0; }
.controls label { display: flex; gap: 6px; align-items: center; }
table { border-collapse: collapse; width: 100%; background: white; }
td, th { border-bottom: 1px solid #ddd; padding: 6px 8px; text-align: left; font-size: 13px; }
tr { cursor: pointer; }
.table-wrap { max-height: 360px; overflow: auto; border: 1px solid #ddd; }
canvas { width: 100%; height: auto; background: white; border: 1px solid #ddd; display: block; margin: 8px 0; }
.snap table { margin: 8px 0 12px; }
#hover { min-height: 3em; }
"""


def build_payload(rule: dict, studies: list[dict]) -> dict:
    scenarios = {}
    for study in studies:
        scenarios[study["scenario"]] = {
            "summaries": study["summaries"],
            "timelines": study["timelines"],
            "stats_random": study["stats_random"],
            "stats_historical": study["stats_historical"],
            "stored_timeline_ids": study["stored_timeline_ids"],
        }
    return {
        "disclaimer": DISCLAIMER,
        "rule_id": rule["id"],
        "rule_commit": RULE_COMMIT,
        "seed": rule["random_paths"]["seed"],
        "path_count": rule["random_paths"]["count"],
        "engine": studies[0]["engine"] if studies else None,
        "rule": rule,
        "scenarios": scenarios,
        "storage": {
            "summaries": "every path",
            "full_timelines": (
                "every hurt path, every ruin path, every historical window, "
                "the best and worst endings, the worst drawdowns, and up to "
                f"{rule['explorer']['full_timeline_extra_cap']} helped paths"
            ),
        },
    }


def _timeline_blocks(payload: dict):
    if "rules" in payload:
        for by_scenario in payload["rules"].values():
            for block in by_scenario.values():
                yield block
        return
    yield from payload["scenarios"].values()


def compact_timelines(payload: dict) -> dict:
    """Round series used only for drawing. Summaries stay at full precision.

    Full timelines are kept for the documented subset. Cents for dollars and
    1e-5 for drawdowns are enough to read a chart. The headline medians are
    computed from the unrounded summaries.
    """
    series_digits = {
        "wealth_base": 2, "wealth_rule": 2,
        "drawdown_base": 5, "drawdown_rule": 5,
        "runway_base": 3, "runway_rule": 3,
        "weight_base": 4, "weight_rule": 4,
        "volatility": 4, "withdrawal": 2, "inflation": 5, "input_cost": 3,
    }
    for block in _timeline_blocks(payload):
        for timeline in block["timelines"].values():
            for key, digits in series_digits.items():
                values = timeline.get(key)
                if not values:
                    continue
                timeline[key] = [
                    None if value is None else round(value, digits) if isinstance(value, float) else value
                    for value in values
                ]
            for alert in timeline["alerts"]:
                if isinstance(alert.get("score"), float):
                    alert["score"] = round(alert["score"], 8)
                features = alert.get("features") or {}
                for key, value in features.items():
                    if isinstance(value, float):
                        features[key] = round(value, 4)
    payload.setdefault("storage", {})
    payload["storage"]["timeline_precision"] = (
        "Timeline series are rounded (wealth to cents, drawdowns to 1e-5) so the "
        "one-file explorer can be opened locally. Summary statistics are not rounded."
    )
    return payload


def write_html(payload: dict, dest: Path) -> None:
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    blob = base64.b64encode(gzip.compress(raw, mtime=0)).decode("ascii")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>riaguard-sims comparison</title>
<style>{_CSS}</style>
</head>
<body>
<p class="stamp">Analysis report: <a href="../../docs/ANALYSIS_REPORT.md">docs/ANALYSIS_REPORT.md</a>. The same text is in the docx and pdf beside it.</p>
<main id="app">
<h1>Baseline versus the pre-registered rules</h1>
</main>
<script type="text/plain" id="boot">{blob}</script>
<script>{_PAGE}</script>
</body>
</html>
"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")


def write_charts(payload: dict, dest: Path) -> list[Path]:
    written = []
    for scenario, block in payload["scenarios"].items():
        stem = dest / f"{scenario}_ending_gap"
        save_gap_histogram(block["summaries"], scenario, stem)
        written.extend([stem.with_suffix(".png"), stem.with_suffix(".svg")])
        historical = next(row for row in block["summaries"] if row["id"] == "h-2008")
        timeline = block["timelines"][historical["id"]]
        equity = dest / f"{scenario}_h2008_equity"
        save_equity(timeline, historical, equity)
        snaps = dest / f"{scenario}_h2008_snapshots"
        save_snapshots(historical, snaps)
        written.extend([
            equity.with_suffix(".png"), equity.with_suffix(".svg"),
            snaps.with_suffix(".png"), snaps.with_suffix(".svg"),
        ])
        hurt = next((row for row in block["summaries"] if row["hurt"] and row["id"] in block["timelines"]), None)
        if hurt:
            hurt_path = dest / f"{scenario}_hurt_example"
            save_equity(block["timelines"][hurt["id"]], hurt, hurt_path)
            written.extend([hurt_path.with_suffix(".png"), hurt_path.with_suffix(".svg")])
    return written


def _fmt_money(value: float) -> str:
    return f"${value:,.0f}"


def _fmt_pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _spread_line(block: dict, money: bool) -> str:
    fmt = _fmt_money if money else _fmt_pct
    return f"median {fmt(block['median'])}, p10 {fmt(block['p10'])}, p90 {fmt(block['p90'])}"


def write_results_md(payload: dict, dest: Path) -> None:
    lines = [
        "# Study results",
        "",
        "Copyright 2026 Roy Woods",
        "",
        DISCLAIMER,
        "",
        f"Rule `{payload['rule_id']}` was pre-registered in commit `{payload['rule_commit']}`.",
        f"Random-path seed `{payload['seed']}`. Engine that produced these figures: `{payload['engine']}`.",
        "",
        "Helped means the rule ended with more wealth than the baseline. Hurt means it ended with less.",
        "A milder worst drop can still count as hurt when the ending wealth is lower. Those paths are included.",
        "",
        payload["storage"]["full_timelines"] + ". Every path keeps a summary.",
        "",
    ]
    for scenario, block in payload["scenarios"].items():
        stats = block["stats_random"]
        hist = block["stats_historical"]
        lines.extend([
            f"## {scenario}",
            "",
            f"Random paths: {stats['n']}.",
            f"Helped: {stats['helped']} ({stats['helped_rate'] * 100:.1f}%).",
            f"Hurt: {stats['hurt']} ({stats['hurt_rate'] * 100:.1f}%).",
            f"Ties: {stats['tie']}.",
            f"Ending wealth gap (rule minus baseline): {_spread_line(stats['ending_gap'], True)}.",
            f"Baseline ending wealth: {_spread_line(stats['ending_base'], True)}.",
            f"Rule ending wealth: {_spread_line(stats['ending_rule'], True)}.",
            f"Baseline worst drop: {_spread_line(stats['maxdd_base'], False)}.",
            f"Rule worst drop: {_spread_line(stats['maxdd_rule'], False)}.",
            f"Milder worst drop: {stats['milder_drawdown']} ({stats['milder_drawdown_rate'] * 100:.1f}%).",
            f"Worse worst drop: {stats['worse_drawdown']} ({stats['worse_drawdown_rate'] * 100:.1f}%).",
            f"Hurt and still a milder worst drop: {stats['hurt_and_milder_drawdown']}.",
            f"Ruin, baseline: {stats['ruin_base']} ({stats['ruin_base_rate'] * 100:.1f}%).",
            f"Ruin, rule: {stats['ruin_rule']} ({stats['ruin_rule_rate'] * 100:.1f}%).",
            "",
            f"Historical windows: helped {hist['helped']}, hurt {hist['hurt']}, of {hist['n']}.",
            "",
        ])
        for row in block["summaries"]:
            if row["kind"] != "historical":
                continue
            lines.append(
                f"- {row['id']} ({row['name']}): ending gap {_fmt_money(row['ending_gap'])}, "
                f"baseline drop {_fmt_pct(row['maxdd_base'])}, rule drop {_fmt_pct(row['maxdd_rule'])}, "
                f"{'hurt' if row['hurt'] else 'helped' if row['helped'] else 'tie'}, "
                f"alerts {row['alert_count']}."
            )
        lines.append("")
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")


def summaries_differ(left: list[dict], right: list[dict]) -> list[str]:
    """Compare two engines. Wealth uses a small tolerance; labels must agree."""
    problems = []
    right_by_id = {row["id"]: row for row in right}
    for row in left:
        other = right_by_id.get(row["id"])
        if other is None:
            problems.append(f"missing {row['id']}")
            continue
        for key, rtol, atol in (
            ("ending_base", 1e-5, 0.05),
            ("ending_rule", 1e-5, 0.05),
            ("maxdd_base", 1e-6, 1e-8),
            ("maxdd_rule", 1e-6, 1e-8),
        ):
            a = float(row[key])
            b = float(other[key])
            if abs(a - b) > atol + rtol * max(abs(a), abs(b)):
                problems.append(f"{row['id']} {key} {a} vs {b}")
        if row["hurt"] != other["hurt"] or row["helped"] != other["helped"]:
            if abs(row["ending_gap"]) > 0.05 or abs(other["ending_gap"]) > 0.05:
                problems.append(f"{row['id']} label {row['helped']}/{row['hurt']} vs {other['helped']}/{other['hurt']}")
        if len(problems) > 20:
            break
    return problems
