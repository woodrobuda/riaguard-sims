# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Build the plain-language analysis report from holdout results JSON.

Every count, rate, dollar figure, and commit hash is read from that JSON.
The prose around those figures does not hard-code a result.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from riaguard_sims.docxgen import markdown_to_docx
from riaguard_sims.pdftext import write_pdf

RULE_ORDER = (
    "fixed_share_on_direction",
    "gradual_steps",
    "vol_scaled",
    "timed_reentry",
    "severity_gate",
)

SCENARIO_TITLE = {
    "business": "Harborline Supply, a fictional small business",
    "retiree": "Jordan Hale, a fictional retiree",
}

RULE_BLURB = {
    "fixed_share_on_direction": (
        "This is the reference rule, left unchanged. When the 20-day average crosses below "
        "the 80-day average, half of the risky sleeve moves to cash on the next bar. When the "
        "20-day average crosses back above the 80-day average, the original mix is restored "
        "on the next bar. It does not scale the cut, wait for a larger score, or return early."
    ),
    "gradual_steps": (
        "Instead of cutting the risky sleeve in half at once, this rule steps it down after "
        "each down-cross and steps it back up after each up-cross. The step is a fraction of "
        "the starting risky weight. A floor stops the weight from falling further. The same "
        "20/80 signal and the same one-bar delay apply."
    ),
    "vol_scaled": (
        "After a down-cross, and until an up-cross, the risky weight is the starting weight "
        "times the smaller of 1 and a target volatility divided by recent volatility. Recent "
        "volatility uses only returns that have already happened. Until that window is full, "
        "the weight stays at the start. An up-cross restores the starting weight."
    ),
    "timed_reentry": (
        "A down-cross still cuts the risky weight in half, as in the reference rule. The way "
        "back differs. A time-limit point restores the starting weight after a fixed number of "
        "bars even if the 20/80 signal has not crossed up. The faster-signal point also restores "
        "the starting weight when a 10/40 average crosses up."
    ),
    "severity_gate": (
        "Direction changes are ignored unless the alert score is far enough from zero. A down-cross "
        "cuts the risky weight in half only when the score is at or below the negative of the "
        "threshold. An up-cross restores the starting weight only when the score is at or above "
        "the threshold. Smaller crosses leave the mix where it was."
    ),
}


def money(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.0f}"


def pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def rate(value: float) -> str:
    return f"{value * 100:.1f}%"


def moves(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.2f}"


def move_word(value: float) -> str:
    text = moves(value)
    if text == "1":
        return "1 move"
    return f"{text} moves"


def _rules(results: dict, scenario: str) -> list[tuple[str, dict]]:
    block = results["rules"][scenario]
    ordered = [rule_id for rule_id in RULE_ORDER if rule_id in block]
    ordered.extend(rule_id for rule_id in block if rule_id not in ordered)
    return [(rule_id, block[rule_id]) for rule_id in ordered]


def _gap_sentence(results: dict, scenario: str) -> str:
    rows = _rules(results, scenario)
    negative = [rule_id for rule_id, block in rows if block["stats_random"]["ending_gap"]["median"] < 0]
    positive = [rule_id for rule_id, block in rows if block["stats_random"]["ending_gap"]["median"] > 0]
    best_id, best = max(rows, key=lambda item: item[1]["stats_random"]["ending_gap"]["median"])
    worst_id, worst = min(rows, key=lambda item: item[1]["stats_random"]["ending_gap"]["median"])
    best_stats = best["stats_random"]
    title = SCENARIO_TITLE[scenario]
    return (
        f"For {title}, on the holdout, {len(negative)} of {len(rows)} rules had a negative median "
        f"ending gap and {len(positive)} had a positive one. The highest median ending gap was "
        f"{best_id} ({best['point']}) at {money(best_stats['ending_gap']['median'])} "
        f"(p10 {money(best_stats['ending_gap']['p10'])}, p90 {money(best_stats['ending_gap']['p90'])}, "
        f"hurt on {rate(best_stats['hurt_rate'])} of paths). "
        f"The lowest was {worst_id} ({worst['point']}) at {money(worst['stats_random']['ending_gap']['median'])}."
    )


def render_analysis(results: dict) -> str:
    """Return the report markdown. Numbers come only from ``results``."""
    econ = results["economics"]
    data = results["data"]
    lines = [
        "# Analysis report",
        "",
        "Copyright 2026 Roy Woods",
        "",
        results["disclaimer"],
        "",
        "Harborline Supply and Jordan Hale are fictional. Nothing in this report is an order.",
        "",
        "## 1. Executive summary",
        "",
        "The question is whether acting on a pre-registered alert left the fictional portfolio "
        "with more money at the end than ignoring the alert. Helped means the rule ended higher. "
        "Hurt means it ended lower. A smaller worst drop does not change that label.",
        "",
        _gap_sentence(results, "business"),
        "",
        _gap_sentence(results, "retiree"),
        "",
        "These headline figures are the holdout paths. The rule settings were chosen earlier, "
        f"on a different seed ({results['selection_seed']}), and then frozen in commit "
        f"`{results['freeze_commit']}`. They were not changed after the holdout was scored.",
        "",
        "## 2. The question being tested",
        "",
        "Each path is run twice on the same prices. The baseline keeps the starting mix and "
        "ignores alerts. The rule may move part of the risky sleeve into cash, and later back, "
        "using only the pre-registered signal. The comparison is ending wealth, the worst drop, "
        "whether the money ran out, and how often the mix changed. riaguard analyzes and alerts. "
        "It does not place a trade.",
        "",
        "## 3. The scenarios and the fictional people",
        "",
        f"Harborline Supply is a fictional business. The study starts it at {money(econ['business_wealth'])}, "
        f"with {econ['business_weight']:.0%} in the risky sleeve. The {money(econ['business_outflow'])} monthly "
        "operating outflow is the divisor for the cash-runway display. It is not taken out of wealth "
        "on each bar. The input-cost series is drawn and shown, and the rules do not read it.",
        "",
        f"Jordan Hale is a fictional retiree. The study starts Jordan at {money(econ['retiree_wealth'])}, "
        f"with {econ['retiree_weight']:.0%} in the risky sleeve. Both arms withdraw "
        f"{money(econ['retiree_withdrawal'])} a year, split across {econ['periods_per_year']} bars, after "
        "each bar's return. A path is ruined when wealth reaches zero. Even-numbered retiree paths "
        "use the calmer random settings. Odd-numbered paths use the stressed settings.",
        "",
        "## 4. Data",
        "",
        f"Retrieval date for the license check: {data['retrieval_date']}.",
        "",
        data["decision"],
        "",
        f"Status of the 2000-02, 2008-09, and 2022 windows: {data['status']}.",
        "",
        "Random paths are synthetic as well. They are seeded Gaussian prices from the riaguard CLI, "
        f"not a market tape. The selection seed is {results['selection_seed']} "
        f"({results['selection_paths']} paths, through "
        f"{results['selection_seed'] + results['selection_paths'] - 1}). "
        f"The holdout seed is {results['holdout_seed']} "
        f"({results['holdout_paths']} paths, through "
        f"{results['holdout_seed'] + results['holdout_paths'] - 1}). "
        f"Each path has {results['n_bars']} bars starting {results['start']}. "
        "Neither range overlaps the other, and neither overlaps the earlier published sample "
        "20261212 through 20262211.",
        "",
        "Sources that were read and not copied into this repository:",
        "",
    ]
    for source in data["sources"]:
        used = "used" if source["used"] else "not used"
        lines.append(f"- {source['name']} ({used}). {source['url']} {source['terms']}")
    lines.extend([
        "",
        "Daily bars were not clearly allowed for redistribution, and neither were the monthly "
        "files. The stress windows stay on the synthetic weekday stand-ins already in the code. "
        "Those stand-ins are regenerated from fixed seeds. Tests do not download them.",
        "",
        "## 5. Each response rule",
        "",
        "The reference rule was committed before any comparison. Each alternative grid was "
        "committed before any score for that rule. The chosen grid point, where a rule has a "
        "grid, was frozen before the holdout.",
        "",
    ])
    for rule_id in RULE_ORDER:
        commit = results["pre_registration"][rule_id]
        if rule_id == "fixed_share_on_direction":
            point = "registered parameters, not re-selected"
        else:
            point = results["chosen"][rule_id]
        lines.extend([
            f"### {rule_id}",
            "",
            RULE_BLURB[rule_id],
            "",
            f"Pre-registration commit: `{commit}`. Headline point: {point}.",
            "",
        ])
    lines.extend([
        "## 6. Method",
        "",
        "The baseline pays no trading cost because the mix never changes. The rule pays "
        f"{econ['cost_bps']:g} basis points of the absolute change in the risky weight on the bar "
        f"the new weight takes effect. Cash earns {econ['cash_annual_rate']:.0%} a year, split across "
        f"{econ['periods_per_year']} bars, on the uninvested share. A change starts "
        f"{econ['delay_bars']} bar after the alert.",
        "",
        "Grid points were scored only on the selection seed. For each alternative rule, the "
        "chosen point is the one with the highest average, across the business and the retiree, "
        "of the median ending gap. A tie would prefer a milder worst drop, and then the earlier "
        "point in the rule file. The reference rule was not put through that choice. The holdout "
        "seed was not used while a point was still open. After commit "
        f"`{results['freeze_commit']}`, the points stayed put.",
        "",
        "Selection-set scores, which are not the headline, were:",
        "",
    ])
    for row in results["selection"]:
        mark = "chosen" if row["chosen"] else "not chosen"
        lines.append(
            f"- {row['rule']} {row['point']} ({mark}): average median gap {money(row['score'])}; "
            f"business median gap {money(row['median_gap']['business'])}; "
            f"retiree median gap {money(row['median_gap']['retiree'])}."
        )
    engines = results["engines"]
    if engines["compare_ok"]:
        engine_line = (
            f"The published figures were produced by the {results['published_engine']} CLI "
            f"(riaguard `{results['riaguard_commit']}`). Rust was run on the same study. "
            "Python and Rust produced the same path summaries under the study tolerances."
        )
        engine_mark = "Engine check: difference list is empty."
    else:
        preview = "; ".join(engines["differences"][:5])
        engine_line = (
            f"The published figures were produced by the {results['published_engine']} CLI "
            f"(riaguard `{results['riaguard_commit']}`). Python and Rust differed on "
            f"{len(engines['differences'])} checks. First differences: {preview}."
        )
        engine_mark = f"Engine check: {len(engines['differences'])} differences."
    lines.extend(["", engine_line, "", engine_mark, ""])
    lines.extend([
        "The HTML explorer stores a summary for every path. A full timeline is stored for "
        f"every synthetic stress window, every ruin path, the 40 largest shortfalls, and 8 paths "
        f"where the rule finished furthest ahead. {results['timeline_cap']}",
        "",
        "## 7. Results by rule",
        "",
        "Ending gap is rule ending wealth minus baseline ending wealth. A negative number means "
        "the rule finished with less. Worst drop is the deepest decline from a peak (more negative "
        "is worse). Ruin is the share of paths that reached zero. Moves is the median number of "
        "times the risky weight changed.",
        "",
    ])
    for scenario, _title in SCENARIO_TITLE.items():
        lines.extend([
            f"### {SCENARIO_TITLE[scenario]}",
            "",
            "| Rule | Point | Helped | Hurt | Gap median | p10 | p90 | Worst drop | Baseline drop | Ruin | Moves |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ])
        for rule_id, block in _rules(results, scenario):
            stats = block["stats_random"]
            lines.append(
                "| {rule} | {point} | {helped} | {hurt} | {median} | {p10} | {p90} | {dd} | {base} | {ruin} | {moves} |".format(
                    rule=rule_id,
                    point=block["point"],
                    helped=rate(stats["helped_rate"]),
                    hurt=rate(stats["hurt_rate"]),
                    median=money(stats["ending_gap"]["median"]),
                    p10=money(stats["ending_gap"]["p10"]),
                    p90=money(stats["ending_gap"]["p90"]),
                    dd=pct(stats["maxdd_rule"]["median"]),
                    base=pct(stats["maxdd_base"]["median"]),
                    ruin=rate(stats["ruin_rule_rate"]),
                    moves=moves(stats["moves_median"]),
                )
            )
        lines.extend([
            "",
            f"![Median ending gap by rule, {scenario}](analysis_charts/median_gap_{scenario}.png)",
            "",
            f"![Share of paths the rule hurt, {scenario}](analysis_charts/hurt_rate_{scenario}.png)",
            "",
        ])
        for rule_id, block in _rules(results, scenario):
            stats = block["stats_random"]
            lines.append(
                f"{rule_id} ({block['point']}): helped {stats['helped']} of {stats['n']} "
                f"({rate(stats['helped_rate'])}), hurt {stats['hurt']} ({rate(stats['hurt_rate'])}), "
                f"ties {stats['tie']}. Median ending gap {money(stats['ending_gap']['median'])} "
                f"(p10 {money(stats['ending_gap']['p10'])}, p90 {money(stats['ending_gap']['p90'])}). "
                f"Median worst drop {pct(stats['maxdd_rule']['median'])} with the rule and "
                f"{pct(stats['maxdd_base']['median'])} if alerts were ignored. "
                f"Milder worst drop on {stats['milder_drawdown']} paths, of which "
                f"{stats['hurt_and_milder_drawdown']} still ended lower. "
                f"Ruin: baseline {stats['ruin_base']} ({rate(stats['ruin_base_rate'])}), "
                f"rule {stats['ruin_rule']} ({rate(stats['ruin_rule_rate'])}). "
                f"Median number of weight changes {moves(stats['moves_median'])}, median turnover "
                f"{stats['turnover_median']:.4f}."
            )
            lines.append("")
    lines.extend([
        "## 8. Where each rule helped and where it cost something",
        "",
        "The largest shortfall below is the holdout path with the lowest ending gap for that "
        "rule. The largest gain is the path with the highest ending gap. Both are seeded random "
        "paths, not a market tape.",
        "",
    ])
    loss = results.get("charts", {}).get("loss")
    if loss:
        summary = loss["summary"]
        lines.extend([
            f"![A holdout path where {loss['rule']} finished lower, {loss['scenario']}](analysis_charts/loss_example.png)",
            "",
            f"The chart is {loss['scenario']} path {summary['id']} under {loss['rule']}. "
            f"Ending gap {money(summary['ending_gap'])}. "
            f"Worst drop {pct(summary['maxdd_rule'])} with the rule and {pct(summary['maxdd_base'])} "
            "if the alerts were ignored.",
            "",
        ])
    for scenario in SCENARIO_TITLE:
        lines.append(f"### {SCENARIO_TITLE[scenario]}")
        lines.append("")
        for rule_id, block in _rules(results, scenario):
            worst = block["examples"]["worst"]
            best = block["examples"]["best"]
            cost_bits = []
            if worst["hurt"] and worst["milder_drawdown"]:
                cost_bits.append("The shortfall came with a milder worst drop.")
            elif worst["hurt"] and worst["worse_drawdown"]:
                if pct(worst["maxdd_rule"]) == pct(worst["maxdd_base"]):
                    cost_bits.append("The displayed worst drops match; the rule is only a hair deeper.")
                else:
                    cost_bits.append("The shortfall came with a deeper worst drop.")
            if worst["ruin_rule"] and not worst["ruin_base"]:
                cost_bits.append("The rule's wealth reached zero and the baseline's did not.")
            extra = " ".join(cost_bits)
            lines.append(
                f"- {rule_id} cost the most on path {worst['id']}: ending gap {money(worst['ending_gap'])} "
                f"after {move_word(worst['moves'])} (turnover {worst['turnover']:.4f}) and {worst['alert_count']} alerts. "
                f"Worst drop {pct(worst['maxdd_rule'])} versus {pct(worst['maxdd_base'])}. {extra}".rstrip()
            )
            lines.append(
                f"- {rule_id} gained the most on path {best['id']}: ending gap {money(best['ending_gap'])} "
                f"after {move_word(best['moves'])}. Worst drop {pct(best['maxdd_rule'])} versus {pct(best['maxdd_base'])}."
            )
        lines.append("")
    lines.extend([
        "## 9. Historical periods",
        "",
        "These three windows are synthetic stand-ins. They are shaped to published peak dates, "
        "trough dates, and peak-to-trough declines. They are not an S&P tape, and they are not "
        "the random-path sample. Every rule, including the reference, is scored on the same three windows.",
        "",
        "![Ending gap on the synthetic stress windows](analysis_charts/historical_gaps.png)",
        "",
    ])
    for scenario in SCENARIO_TITLE:
        lines.extend([
            f"### {SCENARIO_TITLE[scenario]}",
            "",
            "| Rule | Window | Ending gap | Label | Rule worst drop | Baseline worst drop |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for rule_id, block in _rules(results, scenario):
            for row in block["examples"]["historical"]:
                label = "hurt" if row["hurt"] else "helped" if row["helped"] else "tie"
                lines.append(
                    f"| {rule_id} | {row['id']} {row['name']} | {money(row['ending_gap'])} | {label} | "
                    f"{pct(row['maxdd_rule'])} | {pct(row['maxdd_base'])} |"
                )
        lines.append("")
    lines.extend([
        "## 10. Limitations and threats to validity",
        "",
        "The random paths and the stress windows are synthetic. A result here is not a result "
        "on a tradable index. The stress windows are smoothed toward a published decline and then "
        "given Gaussian noise, so they do not have the day-to-day jumps of a real bear market.",
        "",
        "The alert is one moving-average cross. Other signals could rank the rules differently. "
        "The selection set is "
        f"{results['selection_paths']} paths. A different selection sample could have frozen a "
        "different grid point. The holdout was not used to change that choice, which avoids one "
        "kind of overfitting and does not remove model risk.",
        "",
        "There are no taxes, no fees beyond the flat "
        f"{econ['cost_bps']:g} basis-point charge, no bid that moves with trade size, and no "
        "gap between the alert and a real broker. Cash earns a constant "
        f"{econ['cash_annual_rate']:.0%}. Inflation is drawn on the explorer and does not change "
        "the mix or the ending-wealth label. The business outflow is a runway label, not a cash "
        "expense taken from the portfolio. The retiree's withdrawal does not change with markets.",
        "",
        "Helped and hurt are about ending wealth on these paths. A rule can lose ending wealth "
        "and still show a milder worst drop. That case is counted as hurt and is included. "
        "Median results hide the tails; the p10, the p90, and the worked loss on each rule are "
        "there so the tails stay visible. Losers stay in the table.",
        "",
        "## 11. How to reproduce it, and how to explore it",
        "",
        "The rule files under `config/rules/` and `config/response_rule.json` are the "
        "pre-registration. `config/rules_frozen.json` is the freeze. The holdout command refuses "
        "to run if that freeze file has uncommitted edits.",
        "",
        "```",
        "python -m riaguard_sims select-rules --engine python --out /tmp/selection",
        "python -m riaguard_sims holdout --compare --out examples/study",
        "python -m riaguard_sims analysis-report --results examples/study/holdout_results.json --out docs",
        "```",
        "",
        f"Selection seed {results['selection_seed']}. Holdout seed {results['holdout_seed']}. "
        f"Freeze commit `{results['freeze_commit']}`.",
        "",
        "Open `examples/study/explorer.html` in a browser. It is one file. It does not load a "
        "script, a font, or a data file from the network, and it does not animate. The comparison "
        "table at the top lists every rule. Choosing a rule, or clicking its row, switches the "
        "path table and the timeline. The path table opens on where that rule hurt. Summaries "
        "cover every path. Full timelines cover the stress windows, the ruin paths, and the "
        "extreme ending gaps described above.",
        "",
        "This report is `docs/ANALYSIS_REPORT.md`, with `docs/ANALYSIS_REPORT.docx` and "
        "`docs/ANALYSIS_REPORT.pdf` written from the same text.",
        "",
        "## 12. Not financial advice",
        "",
        results["disclaimer"],
        "",
        "The output is a suggestion of what the pre-registered illustration did on synthetic "
        "paths. It is not a recommendation to buy, sell, or hold any security, and it is not "
        "advice about Harborline Supply or Jordan Hale, because those are not real accounts.",
        "",
    ])
    return "\n".join(lines)


def _bar_chart(labels: list[str], series: dict[str, list[float]], title: str, ylabel: str, dest: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    xs = list(range(len(labels)))
    width = 0.36
    colors = {"business": "#1d4e4a", "retiree": "#9b2226"}
    offsets = [-width / 2, width / 2]
    for offset, (name, values) in zip(offsets, series.items()):
        ax.bar([x + offset for x in xs], values, width, label=name, color=colors.get(name, "#333"))
    ax.axhline(0.0, color="#222", linewidth=0.8)
    ax.set_xticks(xs, labels, rotation=15, ha="right")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.legend(frameon=False)
    fig.tight_layout()
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=120)
    plt.close(fig)


def write_charts(results: dict, chart_dir: Path) -> list[Path]:
    written = []
    labels = [rule_id.replace("_", "\n") for rule_id, _block in _rules(results, "business")]
    for scenario in ("business", "retiree"):
        gaps = [block["stats_random"]["ending_gap"]["median"] for _rule, block in _rules(results, scenario)]
        hurt = [block["stats_random"]["hurt_rate"] * 100 for _rule, block in _rules(results, scenario)]
        gap_path = chart_dir / f"median_gap_{scenario}.png"
        hurt_path = chart_dir / f"hurt_rate_{scenario}.png"
        _bar_chart(labels, {scenario: gaps}, f"{scenario}: median ending gap", "Dollars", gap_path)
        _bar_chart(labels, {scenario: hurt}, f"{scenario}: share of paths the rule hurt", "Percent", hurt_path)
        written.extend([gap_path, hurt_path])
    windows = [row["id"] for row in _rules(results, "business")[0][1]["examples"]["historical"]]
    for scenario in ("business", "retiree"):
        # One series per rule would overcrowd. Use the reference and each rule as grouped by window
        # in a later panel. Here: ending gap by rule for each window, business and retiree as two files.
        values = []
        for _rule, block in _rules(results, scenario):
            by_id = {row["id"]: row["ending_gap"] for row in block["examples"]["historical"]}
            values.append([by_id[window] for window in windows])
        fig, ax = plt.subplots(figsize=(8.4, 4.6))
        xs = list(range(len(windows)))
        width = 0.15
        for index, (rule_id, _block) in enumerate(_rules(results, scenario)):
            shift = (index - 2) * width
            ax.bar([x + shift for x in xs], values[index], width, label=rule_id.replace("_", " "))
        ax.axhline(0.0, color="#222", linewidth=0.8)
        ax.set_xticks(xs, windows)
        ax.set_title(f"{scenario}: ending gap on synthetic stand-ins")
        ax.set_ylabel("Dollars")
        ax.legend(frameon=False, fontsize=7)
        fig.tight_layout()
        dest = chart_dir / f"historical_gaps_{scenario}.png"
        fig.savefig(dest, dpi=120)
        plt.close(fig)
        written.append(dest)
    fig, axes = plt.subplots(2, 1, figsize=(8.4, 7.2), sharex=True)
    for ax, scenario in zip(axes, ("business", "retiree")):
        width = 0.15
        xs = list(range(len(windows)))
        for index, (rule_id, block) in enumerate(_rules(results, scenario)):
            by_id = {row["id"]: row["ending_gap"] for row in block["examples"]["historical"]}
            shift = (index - 2) * width
            ax.bar([x + shift for x in xs], [by_id[window] for window in windows], width, label=rule_id.replace("_", " "))
        ax.axhline(0.0, color="#222", linewidth=0.8)
        ax.set_title(scenario)
        ax.legend(frameon=False, fontsize=7)
    axes[1].set_xticks(list(range(len(windows))), windows)
    fig.suptitle("Ending gap on synthetic stand-ins")
    fig.tight_layout()
    combined = chart_dir / "historical_gaps.png"
    fig.savefig(combined, dpi=120)
    plt.close(fig)
    written.append(combined)
    loss = results.get("charts", {}).get("loss")
    if loss:
        timeline = loss["timeline"]
        fig, ax = plt.subplots(figsize=(8.4, 4.6))
        ax.plot(timeline["wealth_base"], color="#5c6b73", label="Baseline, alerts ignored")
        ax.plot(timeline["wealth_rule"], color="#0b6e4f", label=loss["rule"])
        ax.set_title(
            f"{loss['scenario']} {loss['summary']['id']}: synthetic path, "
            f"gap {money(loss['summary']['ending_gap'])}"
        )
        ax.set_ylabel("Dollars")
        ax.legend(frameon=False)
        fig.tight_layout()
        dest = chart_dir / "loss_example.png"
        fig.savefig(dest, dpi=120)
        plt.close(fig)
        written.append(dest)
    return written


def write_analysis(results: dict, docs_dir: Path) -> dict[str, Path]:
    docs_dir.mkdir(parents=True, exist_ok=True)
    chart_dir = docs_dir / "analysis_charts"
    write_charts(results, chart_dir)
    markdown = render_analysis(results)
    md_path = docs_dir / "ANALYSIS_REPORT.md"
    docx_path = docs_dir / "ANALYSIS_REPORT.docx"
    pdf_path = docs_dir / "ANALYSIS_REPORT.pdf"
    md_path.write_text(markdown, encoding="utf-8")
    markdown_to_docx(markdown, docx_path, image_root=docs_dir)
    write_pdf(markdown, pdf_path, image_root=docs_dir)
    return {"markdown": md_path, "docx": docx_path, "pdf": pdf_path}


def load_results(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def render_summary(results: dict) -> str:
    """Short results note. The same formatters as the full report."""
    lines = [
        "# Holdout results",
        "",
        "Copyright 2026 Roy Woods",
        "",
        results["disclaimer"],
        "",
        "The full plain-language write-up is `docs/ANALYSIS_REPORT.md`. "
        "It is generated from `examples/study/holdout_results.json`.",
        "",
        f"Selection seed `{results['selection_seed']}`. Holdout seed `{results['holdout_seed']}`. "
        f"Freeze commit `{results['freeze_commit']}`. Engine `{results['published_engine']}`.",
        "",
        "The 2000-02, 2008-09, and 2022 windows are synthetic stand-ins. "
        f"License check date: {results['data']['retrieval_date']}.",
        "",
        _gap_sentence(results, "business"),
        "",
        _gap_sentence(results, "retiree"),
        "",
    ]
    for scenario in ("business", "retiree"):
        lines.extend([
            f"## {SCENARIO_TITLE[scenario]}",
            "",
            "| Rule | Point | Helped | Hurt | Gap median | p10 | p90 | Worst drop | Baseline drop | Ruin | Moves |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ])
        for rule_id, block in _rules(results, scenario):
            stats = block["stats_random"]
            lines.append(
                "| {rule} | {point} | {helped} | {hurt} | {median} | {p10} | {p90} | {dd} | {base} | {ruin} | {moves} |".format(
                    rule=rule_id,
                    point=block["point"],
                    helped=rate(stats["helped_rate"]),
                    hurt=rate(stats["hurt_rate"]),
                    median=money(stats["ending_gap"]["median"]),
                    p10=money(stats["ending_gap"]["p10"]),
                    p90=money(stats["ending_gap"]["p90"]),
                    dd=pct(stats["maxdd_rule"]["median"]),
                    base=pct(stats["maxdd_base"]["median"]),
                    ruin=rate(stats["ruin_rule_rate"]),
                    moves=moves(stats["moves_median"]),
                )
            )
        lines.append("")
    return "\n".join(lines) + "\n"

