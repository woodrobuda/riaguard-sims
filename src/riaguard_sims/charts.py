# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Static PNG and SVG charts. No animation."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _gaps(summaries: list[dict], kind: str) -> list[float]:
    return [row["ending_gap"] for row in summaries if row["kind"] == kind]


def save_gap_histogram(summaries: list[dict], scenario: str, dest: Path) -> None:
    gaps = _gaps(summaries, "random")
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    ax.hist(gaps, bins=40, color="#1d4e4a", edgecolor="white")
    ax.axvline(0.0, color="#9b2226", linewidth=1.2)
    ax.set_title(f"{scenario}: rule ending wealth minus baseline")
    ax.set_xlabel("Dollars (positive means the rule finished higher)")
    ax.set_ylabel("Random paths")
    fig.tight_layout()
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest.with_suffix(".png"), dpi=120)
    fig.savefig(dest.with_suffix(".svg"))
    plt.close(fig)


def save_equity(timeline: dict, summary: dict, dest: Path) -> None:
    dates = [item[:10] for item in timeline["index"]]
    xs = list(range(len(dates)))
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    ax.plot(xs, timeline["wealth_base"], color="#5c6b73", label="Baseline, alerts ignored", linewidth=1.3)
    ax.plot(xs, timeline["wealth_rule"], color="#0b6e4f", label="Pre-registered rule", linewidth=1.3)
    for alert in timeline["alerts"]:
        color = "#9b2226" if alert["crossed"] == "down" else "#1b4332"
        ax.axvline(alert["bar"], color=color, alpha=0.35, linewidth=0.8)
    if timeline.get("stress_start") and timeline.get("stress_end"):
        start = dates.index(timeline["stress_start"][:10])
        end = dates.index(timeline["stress_end"][:10])
        ax.axvspan(start, end, color="#c4b49a", alpha=0.25, label="Published stress window")
    mid = summary["middle_bar"]
    ax.scatter([0, mid, len(xs) - 1], [timeline["wealth_base"][0], timeline["wealth_base"][mid], timeline["wealth_base"][-1]], color="#5c6b73", s=18, zorder=3)
    ax.scatter([0, mid, len(xs) - 1], [timeline["wealth_rule"][0], timeline["wealth_rule"][mid], timeline["wealth_rule"][-1]], color="#0b6e4f", s=18, zorder=3)
    ax.set_title(f"{summary['scenario']} {summary['id']}: portfolio value")
    ax.set_ylabel("Dollars")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest.with_suffix(".png"), dpi=120)
    fig.savefig(dest.with_suffix(".svg"))
    plt.close(fig)


def save_snapshots(summary: dict, dest: Path) -> None:
    labels = ["Start", "Middle", "End"]
    base_w = [summary["wealth_start_base"], summary["wealth_middle_base"], summary["ending_base"]]
    rule_w = [summary["wealth_start_rule"], summary["wealth_middle_rule"], summary["ending_rule"]]
    base_r = [summary["runway_start_base"], summary["runway_middle_base"], summary["runway_end_base"]]
    rule_r = [summary["runway_start_rule"], summary["runway_middle_rule"], summary["runway_end_rule"]]
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 4.2))
    xpos = list(range(3))
    width = 0.36
    axes[0].bar([x - width / 2 for x in xpos], base_w, width, color="#5c6b73", label="Baseline")
    axes[0].bar([x + width / 2 for x in xpos], rule_w, width, color="#0b6e4f", label="Rule")
    axes[0].set_xticks(xpos, labels)
    axes[0].set_title("Portfolio value")
    axes[0].legend(frameon=False, fontsize=8)
    axes[1].bar([x - width / 2 for x in xpos], base_r, width, color="#5c6b73", label="Baseline")
    axes[1].bar([x + width / 2 for x in xpos], rule_r, width, color="#0b6e4f", label="Rule")
    axes[1].set_xticks(xpos, labels)
    axes[1].set_title("Cash runway (months)")
    fig.suptitle(
        f"{summary['scenario']} {summary['id']}  max drop baseline {summary['maxdd_base']:.3f}, rule {summary['maxdd_rule']:.3f}"
    )
    fig.tight_layout()
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest.with_suffix(".png"), dpi=120)
    fig.savefig(dest.with_suffix(".svg"))
    plt.close(fig)
