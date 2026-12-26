# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Publication-grade charts for the two validation examples."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import FancyBboxPatch

INK = "#1c1915"
MUTED = "#5c6b73"
TEAL = "#0b6e4f"
RED = "#9b2226"
GOLD = "#b0892e"
NAVY = "#1d4e4a"
SLATE = "#3d4f58"
CREAM = "#f6f3ee"
FAIL = "#9b2226"
OK = "#0b6e4f"

EMPIRICAL_ORDER = ("spy_bh", "grok", "gemini", "chatgpt", "claude", "five_equal")
EMPIRICAL_SHORT = {
    "spy_bh": "SPY",
    "grok": "QQQ 3-SMA",
    "gemini": "Dip/mom.",
    "chatgpt": "30-min ORB",
    "claude": "Clock FX",
    "five_equal": "5-sleeve blend",
    "core": "riaguard core",
}
REGIME_ORDER = ("bull_low_vol", "bear_drawdown", "high_rate_inflation", "sideways_choppy")
REGIME_LABELS = {
    "bull_low_vol": "Bull / low-vol",
    "bear_drawdown": "Bear / drawdown",
    "high_rate_inflation": "High-rate / inflation",
    "sideways_choppy": "Sideways / choppy",
}


def _style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.weight": "regular",
            "axes.titlesize": 13,
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#d9d3c9",
            "axes.grid": True,
            "grid.color": "#eee8de",
            "grid.linewidth": 0.6,
            "axes.axisbelow": True,
        }
    )


def _save(fig, dest: Path) -> list[Path]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    png = dest.with_suffix(".png")
    svg = dest.with_suffix(".svg")
    fig.savefig(png, dpi=180, bbox_inches="tight", facecolor="white")
    fig.savefig(svg, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return [png, svg]


def _footer(fig, text: str) -> None:
    fig.text(0.01, 0.01, text, fontsize=7.5, color=MUTED, ha="left")


def chart_cost_drag(results: dict, dest: Path) -> list[Path]:
    _style()
    empirical = results["example_a"]["empirical"]["cost_sweeps"]
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 6.4), gridspec_kw={"width_ratios": [1.35, 1]})
    names = list(EMPIRICAL_ORDER)
    x = list(range(len(names)))
    width = 0.24
    colors = {"0.0": "#8aa39b", "1.0": TEAL, "2.0": RED}
    labels = {"0.0": "0× costs (gross)", "1.0": "1× realistic", "2.0": "2× stressed"}
    for i, mult in enumerate(("0.0", "1.0", "2.0")):
        vals = [empirical[mult][name]["holdout"]["CAGR"] * 100 for name in names]
        axes[0].bar([v + (i - 1) * width for v in x], vals, width, color=colors[mult], label=labels[mult])
    axes[0].axhline(0.0, color=INK, linewidth=0.8)
    axes[0].set_xticks(x, [EMPIRICAL_SHORT[n] for n in names], rotation=15, ha="right")
    axes[0].set_ylabel("Holdout CAGR (%)")
    axes[0].set_title("Empirical 2019–2026 holdout: costs erase high-turnover edges")
    axes[0].legend(frameon=False, fontsize=8)

    synth = results["example_a"]["synthetic"]["holdout"]
    s_names = results["example_a"]["order"]
    sx = list(range(len(s_names)))
    for i, mult in enumerate(("0.0", "1.0", "2.0")):
        vals = [synth[mult]["sleeves"][name]["stats"]["CAGR"] * 100 for name in s_names]
        axes[1].bar([v + (i - 1) * width for v in sx], vals, width, color=colors[mult])
    axes[1].axhline(0.0, color=INK, linewidth=0.8)
    axes[1].set_xticks(sx, [results["example_a"]["labels"][n].replace(" ", "\n") for n in s_names], fontsize=7)
    axes[1].set_title("Synthetic live run (riaguard CLI, disjoint holdout)")
    axes[1].set_ylabel("Holdout CAGR (%)")
    fig.suptitle("Cost-drag reality check: 0× vs 1× vs 2×", fontsize=15, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    _footer(fig, "Analysis, not financial advice.  Copyright 2026 Roy Woods.  Empirical figures from riaguard PR #5.")
    return _save(fig, dest)


def chart_holdout_risk(results: dict, dest: Path) -> list[Path]:
    _style()
    emp = results["example_a"]["empirical"]["cost_sweeps"]["1.0"]
    curves = results["example_a"]["curves"]
    fig = plt.figure(figsize=(12.8, 8.2))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.2, 1], hspace=0.38, wspace=0.28)
    ax_eq = fig.add_subplot(gs[0, :2])
    ax_dd = fig.add_subplot(gs[0, 2])
    ax_sharpe = fig.add_subplot(gs[1, 0])
    ax_calmar = fig.add_subplot(gs[1, 1])
    ax_ddbar = fig.add_subplot(gs[1, 2])

    plot_names = ("spy_bh", "sma_tranches", "clock_fx", "orb_daily", "dip_momentum")
    colors = {
        "spy_bh": MUTED,
        "sma_tranches": TEAL,
        "clock_fx": RED,
        "orb_daily": GOLD,
        "dip_momentum": NAVY,
    }
    xs = list(range(len(curves["index"])))
    for name in plot_names:
        ax_eq.plot(xs, curves["sleeves"][name]["equity"], color=colors[name], linewidth=1.4, label=results["example_a"]["labels"][name])
        ax_dd.plot(xs, [v * 100 for v in curves["sleeves"][name]["drawdown"]], color=colors[name], linewidth=1.3)
    ax_eq.set_title("Synthetic holdout equity (1× costs)")
    ax_eq.set_ylabel("Growth of 1")
    ax_eq.legend(frameon=False, fontsize=7)
    ax_dd.set_title("Synthetic holdout drawdown")
    ax_dd.set_ylabel("Drawdown (%)")

    names = list(EMPIRICAL_ORDER)
    x = list(range(len(names)))
    labels = [EMPIRICAL_SHORT[n] for n in names]
    panels = [
        (ax_sharpe, [emp[n]["holdout"]["Sharpe"] for n in names], "Holdout Sharpe", NAVY),
        (ax_calmar, [emp[n]["holdout"]["Calmar"] for n in names], "Holdout Calmar", TEAL),
        (ax_ddbar, [emp[n]["holdout"]["maxDD"] * 100 for n in names], "Holdout max drop (%)", RED),
    ]
    for ax, values, title, color in panels:
        ax.bar(x, values, color=color)
        ax.axhline(0.0, color=INK, linewidth=0.8)
        ax.set_xticks(x, labels, rotation=20, ha="right")
        ax.set_title(title)
    fig.suptitle("Holdout risk-return and drawdown comparison", fontsize=15, fontweight="bold")
    fig.subplots_adjust(left=0.06, right=0.98, top=0.90, bottom=0.12, hspace=0.42, wspace=0.32)
    _footer(fig, "Analysis, not financial advice.  Copyright 2026 Roy Woods.  QQQ overlay is a risk-shape difference via cash, not excess wealth.")
    return _save(fig, dest)


def chart_regime_heatmap(results: dict, dest: Path) -> list[Path]:
    _style()
    regimes = results["example_a"]["empirical"]["regimes_holdout_1x"]
    names = ["grok", "core", "gemini", "chatgpt", "claude", "five_equal"]
    matrix = []
    for name in names:
        row = []
        for regime in REGIME_ORDER:
            row.append(regimes[name][regime]["excess_CAGR"] * 100)
        matrix.append(row)
    fig, ax = plt.subplots(figsize=(11.6, 6.2))
    norm = TwoSlopeNorm(vmin=-40, vcenter=0.0, vmax=25)
    image = ax.imshow(matrix, cmap="RdYlGn", norm=norm, aspect="auto")
    ax.set_xticks(range(len(REGIME_ORDER)), [REGIME_LABELS[r] for r in REGIME_ORDER])
    ax.set_yticks(range(len(names)), [EMPIRICAL_SHORT.get(n, n) for n in names])
    for i, name in enumerate(names):
        for j, regime in enumerate(REGIME_ORDER):
            value = matrix[i][j]
            ink = "white" if abs(value) >= 18 else INK
            ax.text(j, i, f"{value:+.1f}%", ha="center", va="center", color=ink, fontsize=9)
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04, label="Holdout excess CAGR vs SPY (pp)")
    ax.set_title("Regime-by-regime holdout heatmap, 1× costs (empirical PR #5)")
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    _footer(
        fig,
        "Analysis, not financial advice.  Copyright 2026 Roy Woods.  "
        "Bear/drawdown SPY figures are rebound-heavy days still ≥10% below the prior peak, not a tradable bear-market return.  "
        "QQQ overlay lags those rebounds.",
    )
    return _save(fig, dest)


def chart_insample_oos(results: dict, dest: Path) -> list[Path]:
    _style()
    emp = results["example_b"]["empirical"]["walk_forward"]
    fig, axes = plt.subplots(1, 3, figsize=(12.8, 6.2))
    variants = [
        ("sharpe_gap0", "Sharpe WF\ngap 0"),
        ("calmar_gap0", "Calmar WF\ngap 0"),
        ("sharpe_gap21", "Sharpe WF\ngap 21"),
        ("calmar_gap21", "Calmar WF\ngap 21"),
    ]
    metrics = [("Calmar", "Calmar"), ("Sharpe", "Sharpe"), ("maxDD", "Max drop")]
    x = list(range(len(variants)))
    width = 0.36
    for ax, (metric, title) in zip(axes, metrics):
        sel = [emp[key]["selection"][metric] for key, _ in variants]
        hol = [emp[key]["holdout"][metric] for key, _ in variants]
        if metric == "maxDD":
            sel = [v * 100 for v in sel]
            hol = [v * 100 for v in hol]
        ax.bar([v - width / 2 for v in x], sel, width, color=TEAL, label="Selection (in-sample)")
        ax.bar([v + width / 2 for v in x], hol, width, color=RED, label="Holdout (out-of-sample)")
        ax.axhline(0.0, color=INK, linewidth=0.8)
        ax.set_xticks(x, [label for _, label in variants])
        ax.set_title(title)
        ax.legend(frameon=False, fontsize=7)
    fig.suptitle("In-sample illusion vs out-of-sample reality (empirical walk-forward)", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    _footer(fig, "Analysis, not financial advice.  Copyright 2026 Roy Woods.  Calmar WF looked better in selection and then degraded on the disjoint holdout.")
    return _save(fig, dest)


def chart_overfit_panel(results: dict, dest: Path) -> list[Path]:
    _style()
    emp = results["example_b"]["empirical"]
    fig, axes = plt.subplots(1, 3, figsize=(12.8, 6.3))
    pbo = emp["headline"]["pbo"]
    axes[0].bar(["Selection PBO"], [pbo], color=RED, width=0.45)
    axes[0].axhline(0.5, color=NAVY, linestyle="--", linewidth=1.2, label="Coin-flip line (0.50)")
    axes[0].set_ylim(0, 1)
    axes[0].set_title("PBO (CSCV) = 0.56")
    axes[0].legend(frameon=False, fontsize=8)
    axes[0].text(0, pbo + 0.03, f"{pbo:.2f}", ha="center", fontsize=11)

    dsr_labels = ["Sharpe WF", "Calmar WF"]
    dsr_vals = [emp["dsr"]["sharpe_gap0"], emp["dsr"]["calmar_gap0"]]
    axes[1].bar(dsr_labels, dsr_vals, color=[GOLD, RED], width=0.5)
    axes[1].axhline(0.95, color=NAVY, linestyle="--", linewidth=1.2, label="Gate 0.95")
    axes[1].set_ylim(0, 1.05)
    axes[1].set_title("Deflated Sharpe Ratio fails the gate")
    axes[1].legend(frameon=False, fontsize=8)
    for i, value in enumerate(dsr_vals):
        axes[1].text(i, value + 0.03, f"{value:.2f}", ha="center")

    neigh = emp["neighborhood"]
    labels = [row["label"].replace("ema_cross", "ema").replace("kalman_slope", "kal").replace("butter_trend", "but") for row in neigh]
    values = [row["Calmar"] for row in neigh]
    colors = [RED if row["winner"] else TEAL for row in neigh]
    axes[2].barh(list(range(len(labels))), values, color=colors)
    axes[2].set_yticks(list(range(len(labels))), labels, fontsize=6.5)
    axes[2].invert_yaxis()
    axes[2].set_title("Holdout Calmar of the 19-candidate grid")
    axes[2].set_xlabel("Holdout Calmar")
    fig.suptitle("Overfitting diagnostic panel", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    _footer(fig, "Analysis, not financial advice.  Copyright 2026 Roy Woods.  Red bar is the selection Calmar winner, which ranked last of 19 on the holdout.")
    return _save(fig, dest)


def chart_pipeline(dest: Path) -> list[Path]:
    _style()
    fig, ax = plt.subplots(figsize=(12.8, 6.6))
    ax.set_xlim(0, 12.8)
    ax.set_ylim(0, 6.6)
    ax.axis("off")
    steps = [
        (0.35, 4.5, "1. Pre-register\nrules and costs\nbefore holdout"),
        (2.85, 4.5, "2. Causal delay ≥ 1\nand walk-forward\nOOS stitching"),
        (5.35, 4.5, "3. Non-zero embargo\ngap = 21 /\npurged k-fold"),
        (7.85, 4.5, "4. Cost stress\nat 2× inside\nselection"),
        (10.35, 4.5, "5. Gate on DSR,\nPBO, and\nneighborhood"),
    ]
    for x, y, text in steps:
        box = FancyBboxPatch((x, y), 2.15, 1.55, boxstyle="round,pad=0.04,rounding_size=0.08", facecolor="#e7f2ee", edgecolor=TEAL, linewidth=1.4)
        ax.add_patch(box)
        ax.text(x + 1.07, y + 0.78, text, ha="center", va="center", fontsize=9, color=INK)
    for x in (2.5, 5.0, 7.5, 10.0):
        ax.annotate("", xy=(x + 0.32, 5.25), xytext=(x, 5.25), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.4))
    fail = FancyBboxPatch((0.35, 1.55), 5.7, 2.2, boxstyle="round,pad=0.04,rounding_size=0.08", facecolor="#f8e8e6", edgecolor=RED, linewidth=1.4)
    keep = FancyBboxPatch((6.75, 1.55), 5.7, 2.2, boxstyle="round,pad=0.04,rounding_size=0.08", facecolor="#e7f2ee", edgecolor=TEAL, linewidth=1.4)
    ax.add_patch(fail)
    ax.add_patch(keep)
    ax.text(3.2, 3.35, "Stop: do not deploy", ha="center", fontsize=11, color=RED, fontweight="bold")
    ax.text(
        3.2,
        2.4,
        "High-turnover gross edge dies at 1× costs.\nCalmar WF wins in-sample and loses holdout.\nPBO ≈ 0.56 or DSR < 0.95.\nNeighborhood ranks jump.",
        ha="center",
        va="center",
        fontsize=9,
        color=INK,
    )
    ax.text(9.6, 3.35, "Eligible for further review", ha="center", fontsize=11, color=TEAL, fontweight="bold")
    ax.text(
        9.6,
        2.4,
        "Low turnover, costs survive 2×,\nholdout risk-shape is honest,\nand the overlay is described as cash,\nnot as extra wealth versus SPY.",
        ha="center",
        va="center",
        fontsize=9,
        color=INK,
    )
    ax.set_title("riaguard advisor vetting pipeline", fontsize=16, fontweight="bold", pad=8)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    _footer(fig, "Analysis, not financial advice.  Copyright 2026 Roy Woods.  Never optimize on a single historical max-drawdown trough.")
    return _save(fig, dest)


def write_all_charts(results: dict, dest: Path) -> list[Path]:
    written = []
    written += chart_cost_drag(results, dest / "a_cost_drag")
    written += chart_holdout_risk(results, dest / "a_holdout_risk_return")
    written += chart_regime_heatmap(results, dest / "a_regime_heatmap")
    written += chart_insample_oos(results, dest / "b_insample_vs_oos")
    written += chart_overfit_panel(results, dest / "b_overfit_diagnostics")
    written += chart_pipeline(dest / "b_vetting_pipeline")
    return written
