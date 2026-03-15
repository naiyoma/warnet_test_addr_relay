#!/usr/bin/env python3
"""
Plot zombie address persistence results from PR #33498 simulation.
Usage: python3 plot_zombie.py zombie_results.json
"""

import json
import sys
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

def load_data(path):
    with open(path) as f:
        return json.load(f)

def plot(data):
    future_time = data["future_time"]
    nodes_data = data["nodes"]

    # Build per-node summary: node -> avg age, count, category
    node_names = []
    avg_ages = []
    counts = []
    colors = []

    for tank, addrs in nodes_data.items():
        if not addrs:
            continue
        ages = [a["age_days"] for a in addrs]
        avg_age = sum(ages) / len(ages)
        node_names.append(tank.replace("tank-", "t-"))
        avg_ages.append(round(avg_age, 2))
        counts.append(len(addrs))

        if avg_age >= 19:
            colors.append("#888780")   # source node, unchanged
        elif avg_age >= 10:
            colors.append("#D85A30")   # 13 days group
        else:
            colors.append("#1D9E75")   # 8 days group, postdated

    fig, axes = plt.subplots(2, 1, figsize=(12, 10))
    fig.patch.set_facecolor("white")

    # --- Chart 1: age per node bar chart ---
    ax1 = axes[0]
    ax1.set_facecolor("white")
    x = np.arange(len(node_names))
    bars = ax1.bar(x, avg_ages, color=colors, width=0.6, zorder=2)

    # IsTerrible threshold line
    ax1.axhline(y=30, color="#E24B4A", linestyle="--", linewidth=1.5,
                label="IsTerrible() threshold (30 days)", zorder=3)

    # Injection age line
    ax1.axhline(y=20, color="#888780", linestyle=":", linewidth=1.2,
                label="injection age (20 days)", zorder=3)

    # Annotate bar count
    for bar, count in zip(bars, counts):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                 str(count), ha="center", va="bottom", fontsize=9,
                 color="#444441")

    ax1.set_xticks(x)
    ax1.set_xticklabels(node_names, rotation=35, ha="right", fontsize=10)
    ax1.set_ylabel("average address age (days)", fontsize=11)
    ax1.set_ylim(0, 35)
    ax1.set_title("dead address age per node after getaddr exchange — PR #33498",
                  fontsize=12, fontweight="normal", pad=12)
    ax1.grid(axis="y", color="#D3D1C7", linewidth=0.5, zorder=1)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    legend_patches = [
        mpatches.Patch(color="#888780", label="source node (20 days, unchanged)"),
        mpatches.Patch(color="#D85A30", label="postdated ~13 days by PR #33498"),
        mpatches.Patch(color="#1D9E75", label="postdated ~8 days by PR #33498"),
        mpatches.Patch(color="#E24B4A", label="IsTerrible() threshold (30 days)"),
    ]
    ax1.legend(handles=legend_patches, fontsize=9, loc="upper right",
               framealpha=0.8, edgecolor="#D3D1C7")

    # bar labels note
    ax1.text(0.01, 0.97, "numbers above bars = address count",
             transform=ax1.transAxes, fontsize=8, color="#888780",
             va="top")

    # --- Chart 2: timeline showing zombie effect ---
    ax2 = axes[1]
    ax2.set_facecolor("white")

    days = np.arange(0, 36, 0.1)

    # Without PR: ages linearly, evicted at 30
    without_pr = np.where(days <= 30, days, np.nan)

    # With PR: ages to 20, then reset to ~8 on getaddr, ages again
    with_pr = np.where(
        days <= 20, days,
        np.where(days <= 21, 8.2 + (days - 20) * 0,  # instant reset
        np.where(days <= 35, 8.2 + (days - 21), np.nan))
    )
    # cap at 30 to show it would eventually hit if no further exchange
    with_pr = np.where(with_pr > 30, np.nan, with_pr)

    ax2.plot(days, without_pr, color="#888780", linewidth=2,
             label="without PR #33498 (ages to 30d → evicted)")
    ax2.plot(days, with_pr, color="#1D9E75", linewidth=2,
             label="with PR #33498 (reset to 8d on getaddr → zombie)")
    ax2.axhline(y=30, color="#E24B4A", linestyle="--", linewidth=1.5,
                label="IsTerrible() eviction threshold")

    # Annotate the reset moment
    ax2.annotate("getaddr exchange\n→ timestamp reset\nto now−8 days",
                 xy=(20, 8.2), xytext=(22, 4),
                 arrowprops=dict(arrowstyle="->", color="#444441", lw=1),
                 fontsize=9, color="#444441")

    # Shade the "safe zone" below 30 days
    ax2.fill_between(days, 0, 30, alpha=0.04, color="#1D9E75")

    ax2.set_xlabel("time (days)", fontsize=11)
    ax2.set_ylabel("address age (days)", fontsize=11)
    ax2.set_ylim(0, 35)
    ax2.set_xlim(0, 35)
    ax2.set_title("zombie address persistence — age over time with vs without PR #33498",
                  fontsize=12, fontweight="normal", pad=12)
    ax2.grid(color="#D3D1C7", linewidth=0.5, zorder=1)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(fontsize=9, loc="upper left", framealpha=0.8,
               edgecolor="#D3D1C7")

    plt.tight_layout(pad=2.5)

    out = "zombie_addr_plot.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    print(f"saved to {out}")
    plt.show()

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "zombie_results.json"
    data = load_data(path)
    plot(data)