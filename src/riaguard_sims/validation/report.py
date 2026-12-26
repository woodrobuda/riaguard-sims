# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Plain-English validation report, explorer HTML, and walkthroughs."""

from __future__ import annotations

import base64
import gzip
import json
from pathlib import Path

from riaguard_sims.docxgen import markdown_to_docx
from riaguard_sims.pdftext import write_pdf
from riaguard_sims.pin import RIAGUARD_COMMIT
from riaguard_sims.validation.archive import num, pct

DISCLAIMER = "Analysis, not financial advice."
COPYRIGHT = "Copyright 2026 Roy Woods"

_PAGE = Path(__file__).with_name("explorer.js").read_text(encoding="utf-8")
_CSS = """
body { margin: 0; font: 15px/1.45 sans-serif; color: #1c1915; background: #f6f3ee; }
main { max-width: 1120px; margin: 0 auto; padding: 24px; }
h1, h2, h3 { font-weight: 600; }
.disclaimer { background: #fff4d6; border: 1px solid #e0c36a; padding: 12px 14px; }
.stamp { font-family: ui-monospace, monospace; font-size: 13px; }
.tabs button { font: inherit; margin-right: 8px; }
table { border-collapse: collapse; width: 100%; background: white; margin: 8px 0 16px; }
td, th { border-bottom: 1px solid #ddd; padding: 6px 8px; text-align: left; font-size: 13px; }
"""


def explorer_payload(results: dict) -> dict:
    return {
        "disclaimer": DISCLAIMER,
        "copyright": COPYRIGHT,
        "riaguard_commit": RIAGUARD_COMMIT,
        "empirical_merge_commit": results["example_a"]["empirical"]["source"]["merge_commit"],
        "example_a": {
            "empirical": results["example_a"]["empirical"],
            "synthetic": results["example_a"]["synthetic"],
            "labels": results["example_a"]["labels"],
            "order": results["example_a"]["order"],
        },
        "example_b": {
            "empirical": results["example_b"]["empirical"],
            "synthetic": {
                key: value
                for key, value in results["example_b"]["synthetic"].items()
                if key not in {"selection_stats", "holdout_stats", "selection_stats_2x", "neighborhood"}
            },
        },
    }


def write_html(results: dict, dest: Path) -> None:
    raw = json.dumps(explorer_payload(results), separators=(",", ":")).encode("utf-8")
    blob = base64.b64encode(gzip.compress(raw, mtime=0)).decode("ascii")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>riaguard validation examples</title>
<style>{_CSS}</style>
</head>
<body>
<main id="app">
<p class="disclaimer"><strong>Analysis, not financial advice.</strong> Copyright 2026 Roy Woods.</p>
<h1>riaguard validation examples</h1>
</main>
<script type="text/plain" id="boot">{blob}</script>
<script>{_PAGE}</script>
</body>
</html>
"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")


def _emp_a(results: dict) -> dict:
    return results["example_a"]["empirical"]


def render_example_a(results: dict) -> str:
    emp = _emp_a(results)
    h = emp["headline"]
    synth = results["example_a"]["synthetic"]["holdout"]["1.0"]["sleeves"]
    lines = [
        "# Example A — Strategy vetting and cost-drag reality check",
        "",
        COPYRIGHT,
        "",
        f"**{DISCLAIMER}** Hypothetical research only. riaguard never places orders.",
        "",
        "## Three-minute walkthrough",
        "",
        "A strategy can look attractive before costs and still be a bad live candidate. This example shows that split in two layers.",
        "",
        f"On the 2019–2026 holdout from riaguard PR #5, clock/calendar FX posted a selection Sharpe of {num(h['claude_selection_sharpe_0x'])} at 0× costs, then a holdout CAGR of {pct(h['claude_holdout_cagr_0x'])} at 0× and **{pct(h['claude_holdout_cagr_1x'])} at 1×**. The 30-minute opening-range sleeve lost money even at 0× ({pct(h['orb_holdout_cagr_0x'])}) and lost {pct(h['orb_holdout_cagr_1x'])} at 1×. Daily dip/momentum went from {pct(h['gemini_holdout_cagr_0x'])} at 0× to {pct(h['gemini_holdout_cagr_1x'])} at 1×. The locked five-sleeve blend made {pct(h['five_equal_selection_cagr_1x'])} on selection and {pct(h['five_equal_holdout_cagr_1x'])} on holdout at 1×, versus SPY {pct(h['spy_holdout_cagr_1x'])}.",
        "",
        f"The low-turnover contrast is the 3-tranche 50/150/200-day SMA overlay on QQQ: about {h['grok_trades_per_year_holdout']:.0f} trades a year on the holdout, CAGR {pct(h['grok_holdout_cagr_1x'])} versus SPY {pct(h['spy_holdout_cagr_1x'])}, Sharpe {num(h['grok_holdout_sharpe_1x'])} versus {num(h['spy_holdout_sharpe_1x'])}, Calmar {num(h['grok_holdout_calmar_1x'])} versus {num(h['spy_holdout_calmar_1x'])}, max drop {pct(h['grok_holdout_maxdd_1x'])} versus {pct(h['spy_holdout_maxdd_1x'])}. Holdout correlation to SPY was {num(h['grok_holdout_corr_spy_1x'])}. That is a drawdown and risk-shape difference from sitting in cash. It is not extra wealth versus SPY, and it is not a low-correlation diversifier.",
        "",
        "The live synthetic run repeats the same audit on seeded paths from `data.synthetic_prices`. Those paths are not a market tape. They exist so CI can rerun the workflow offline. On this locked seed the daily clock and range-break stand-ins lost money after 1× costs, and the SMA overlay also lost on the synthetic holdout. That synthetic loss stays in the table. The 2019–2026 QQQ overlay result is the empirical citation, not a claim that every SMA overlay wins on every path.",
        "",
        "## Empirical holdout, cited from riaguard PR #5",
        "",
        "Source: `docs/research/2026-12-25-four-strategy-calmar-report.md` and `2026-12-25-four-strategy-calmar-results.json` in `woodrobuda/riaguard`, merge commit `db8fb80423721a254209bb37a2d4084f6632ef43`. Selection window 2010-01-04 to 2018-12-31. Holdout 2019-01-01 to 2026-12-24. This repository stores derived summary statistics only, not the underlying Yahoo, FRED, or HistData prices.",
        "",
        "| Sleeve | Holdout CAGR 0× | 1× | 2× | Holdout Sharpe 1× | Calmar 1× | Max drop 1× |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name in ("spy_bh", "grok", "gemini", "chatgpt", "claude", "five_equal"):
        sweeps = emp["cost_sweeps"]
        hold = sweeps["1.0"][name]["holdout"]
        lines.append(
            f"| {emp['labels'][name]} | {pct(sweeps['0.0'][name]['holdout']['CAGR'])} | {pct(hold['CAGR'])} | {pct(sweeps['2.0'][name]['holdout']['CAGR'])} | {num(hold['Sharpe'])} | {num(hold['Calmar'])} | {pct(hold['maxDD'])} |"
        )
    lines += [
        "",
        "![Cost-drag comparison](charts/a_cost_drag.png)",
        "",
        "![Holdout risk-return and drawdown](charts/a_holdout_risk_return.png)",
        "",
        "## Regime-by-regime holdout",
        "",
        "Regime labels in the empirical study are causal. A day can sit in more than one regime. Excess CAGR is sleeve minus SPY on the days in that label. SPY's high bear/drawdown figure is the rebound-heavy subset of days still at least 10% below the prior peak. It is not a buy-and-hold bear-market return. The QQQ overlay lagged those rebounds.",
        "",
        "| Sleeve | Bull / low-vol | Bear / drawdown | High-rate / inflation | Sideways / choppy |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name in ("grok", "core", "gemini", "chatgpt", "claude", "five_equal"):
        block = emp["regimes_holdout_1x"][name]
        lines.append(
            "| {label} | {a} | {b} | {c} | {d} |".format(
                label=emp["labels"].get(name, name),
                a=pct(block["bull_low_vol"]["excess_CAGR"]),
                b=pct(block["bear_drawdown"]["excess_CAGR"]),
                c=pct(block["high_rate_inflation"]["excess_CAGR"]),
                d=pct(block["sideways_choppy"]["excess_CAGR"]),
            )
        )
    lines += [
        "",
        "![Regime heatmap](charts/a_regime_heatmap.png)",
        "",
        "## Synthetic live holdout, 1× costs",
        "",
        "These figures come from the locked synthetic pre-registration. Selection seeds and holdout seeds do not overlap. Delay is 1 bar. Costs are 0× / 1× / 2× of 1 + 1 + 2 basis points per side.",
        "",
        "| Sleeve | CAGR | Sharpe | Calmar | Max drop | Trades / year |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for name in results["example_a"]["order"]:
        row = synth[name]
        stats = row["stats"]
        lines.append(
            f"| {results['example_a']['labels'][name]} | {pct(stats['CAGR'])} | {num(stats['Sharpe'])} | {num(stats['Calmar'])} | {pct(stats['maxDD'])} | {row['trades_per_year']:.1f} |"
        )
    lines += [
        "",
        "## Advisor workflow",
        "",
        "1. Write the rule, the cost model, and the holdout window down before scoring.",
        "2. Ask riaguard for causal signals and a one-bar delay. Reject delay 0.",
        "3. Score 0× only as a diagnostic. Decide on 1×, then look at 2×.",
        "4. Keep the disjoint holdout closed until the rule is frozen.",
        "5. Put losers in the headline table. A high-turnover sleeve that dies at 1× is a failed candidate.",
        "6. If a low-turnover overlay has a smaller drawdown, say whether that came from cash, and compare CAGR with the benchmark.",
        "",
        f"**{DISCLAIMER}**",
        "",
    ]
    return "\n".join(lines)


def render_example_b(results: dict) -> str:
    emp = results["example_b"]["empirical"]
    h = emp["headline"]
    syn = results["example_b"]["synthetic"]
    wf = emp["walk_forward"]
    lines = [
        "# Example B — Catching overfitting before deployment",
        "",
        COPYRIGHT,
        "",
        f"**{DISCLAIMER}** Hypothetical research only. riaguard never places orders.",
        "",
        "## Three-minute walkthrough",
        "",
        "Optimizing a walk-forward on Calmar, which is CAGR divided by the single worst drop, can make the selection window look safer. On the empirical study, that is what happened, and the holdout then got worse.",
        "",
        f"In selection, Calmar walk-forward beat Sharpe walk-forward: Calmar {num(h['calmar_wf_selection_calmar'])} versus {num(h['sharpe_wf_selection_calmar'])}, max drop {pct(h['calmar_wf_selection_maxdd'])} versus {pct(h['sharpe_wf_selection_maxdd'])}. On the disjoint holdout, Calmar walk-forward degraded: Calmar {num(h['sharpe_wf_holdout_calmar'])} → {num(h['calmar_wf_holdout_calmar'])}, Sharpe {num(h['sharpe_wf_holdout_sharpe'])} → {num(h['calmar_wf_holdout_sharpe'])}, max drop {pct(h['sharpe_wf_holdout_maxdd'])} → {pct(h['calmar_wf_holdout_maxdd'])}.",
        "",
        f"Selection PBO (CSCV) was {num(h['pbo'])}: picking the top in-sample DSP grid name was no better than a coin flip out of sample. Holdout DSR was {num(h['dsr_sharpe_wf'])} for Sharpe walk-forward and {num(h['dsr_calmar_wf'])} for Calmar walk-forward. Neither cleared 0.95. The selection Calmar winner `ema_cross(50, 150)` ranked last of 19 on holdout Calmar.",
        "",
        "The live synthetic audit repeats the same gates on one seeded path with a disjoint selection slice and holdout slice. A synthetic seed can pass or fail a gate. The published overfitting finding is the empirical PR #5 holdout, not a promise that every synthetic path repeats those exact decimals.",
        "",
        "## Empirical walk-forward, cited from riaguard PR #5",
        "",
        "| Selector | Window | CAGR | Sharpe | Calmar | Max drop |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    rows = [
        ("WF Sharpe, gap 0", "selection", wf["sharpe_gap0"]["selection"]),
        ("WF Sharpe, gap 0", "holdout", wf["sharpe_gap0"]["holdout"]),
        ("WF Calmar, gap 0", "selection", wf["calmar_gap0"]["selection"]),
        ("WF Calmar, gap 0", "holdout", wf["calmar_gap0"]["holdout"]),
        ("WF Sharpe, gap 21", "holdout", wf["sharpe_gap21"]["holdout"]),
        ("WF Calmar, gap 21", "holdout", wf["calmar_gap21"]["holdout"]),
    ]
    for name, window, stats in rows:
        lines.append(
            f"| {name} | {window} | {pct(stats['CAGR'])} | {num(stats['Sharpe'])} | {num(stats['Calmar'])} | {pct(stats['maxDD'])} |"
        )
    lines += [
        "",
        "![In-sample illusion vs out-of-sample reality](charts/b_insample_vs_oos.png)",
        "",
        "![Overfitting diagnostic panel](charts/b_overfit_diagnostics.png)",
        "",
        "## Advisor pre-deployment checklist",
        "",
        "1. Pre-register rules and costs before looking at holdout.",
        "2. Require causal signals, `delay >= 1`, and walk-forward out-of-sample stitching with switching costs.",
        "3. Use a non-zero embargo (`gap=21`) or purged k-fold.",
        "4. Stress costs at 2× inside selection.",
        "5. Gate on DSR, PBO (CSCV), and parameter-neighborhood stability. Do not optimize on a single historical max-drawdown trough.",
        "",
        "![riaguard vetting pipeline](charts/b_vetting_pipeline.png)",
        "",
        "## Synthetic live audit",
        "",
        f"Seed `{syn['seed']}`. Selection Sharpe winner `{syn['sharpe_winner']}`. Selection Calmar winner `{syn['calmar_winner']}`. Holdout Calmar rank of that Calmar winner: {syn['calmar_winner_holdout_rank']} of {syn['n_candidates']}.",
        "",
        f"Synthetic selection PBO: {num(syn['pbo']['pbo'])}. Synthetic holdout DSR: Sharpe-WF {num(syn['dsr']['sharpe_gap0'])}, Calmar-WF {num(syn['dsr']['calmar_gap0'])}. 2× cost stress changed the Sharpe winner: {syn['cost_stress_changed_sharpe_winner']}. Changed the Calmar winner: {syn['cost_stress_changed_calmar_winner']}.",
        "",
        "| Selector | Window | CAGR | Sharpe | Calmar | Max drop |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    sw = syn["walk_forward"]
    for key, title in (
        ("sharpe_gap0", "Sharpe WF, gap 0"),
        ("calmar_gap0", "Calmar WF, gap 0"),
        ("sharpe_gap21", "Sharpe WF, gap 21"),
        ("calmar_gap21", "Calmar WF, gap 21"),
    ):
        for window in ("selection", "holdout"):
            stats = sw[key][window]
            lines.append(
                f"| {title} | {window} | {pct(stats['CAGR'])} | {num(stats['Sharpe'])} | {num(stats['Calmar'])} | {pct(stats['maxDD'])} |"
            )
    lines += [
        "",
        f"Causal check on `ema_cross(50, 150)`: {syn['causal_ema_50_150']}. Purged k-fold folds on the selection slice: {syn['purged_kfold_folds']}.",
        "",
        f"**{DISCLAIMER}**",
        "",
    ]
    return "\n".join(lines)


def render_validation_report(results: dict) -> str:
    return "\n".join(
        [
            "# Validation examples",
            "",
            COPYRIGHT,
            "",
            f"**{DISCLAIMER}**",
            "",
            "These two examples show how riaguard's cost-aware, anti-overfitting audit catches strategies that fail after realistic costs or after a disjoint holdout. Empirical 2010–2026 figures are cited from riaguard PR #5. Live figures are synthetic and reproducible offline.",
            "",
            render_example_a(results).replace("](charts/", "](validation_charts/"),
            "",
            render_example_b(results).replace("](charts/", "](validation_charts/"),
            "",
            "## Reproduce",
            "",
            "```bash",
            "python -m riaguard_sims validate --engine python --out examples/validation --report docs",
            "```",
            "",
            f"**{DISCLAIMER}**",
            "",
        ]
    )


def write_reports(results: dict, examples_dir: Path, docs_dir: Path) -> dict[str, Path]:
    examples_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    example_a = render_example_a(results)
    example_b = render_example_b(results)
    report = render_validation_report(results)
    (examples_dir / "EXAMPLE_A.md").write_text(example_a, encoding="utf-8")
    (examples_dir / "EXAMPLE_B.md").write_text(example_b, encoding="utf-8")
    written["example_a"] = examples_dir / "EXAMPLE_A.md"
    written["example_b"] = examples_dir / "EXAMPLE_B.md"
    report_path = docs_dir / "VALIDATION_REPORT.md"
    report_path.write_text(report, encoding="utf-8")
    written["markdown"] = report_path
    docx_path = docs_dir / "VALIDATION_REPORT.docx"
    markdown_to_docx(report, docx_path, image_root=docs_dir)
    written["docx"] = docx_path
    pdf_path = docs_dir / "VALIDATION_REPORT.pdf"
    charts = docs_dir / "validation_charts"
    write_pdf(report, pdf_path, image_root=docs_dir)
    written["pdf"] = pdf_path
    html_path = examples_dir / "explorer.html"
    write_html(results, html_path)
    written["html"] = html_path
    return written
