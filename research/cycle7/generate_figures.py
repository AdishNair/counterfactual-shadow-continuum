"""Generate Cycle 7 figures from the closed Cycle 6 evidence summary."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


ROOT = Path(__file__).resolve().parent
PAPER = ROOT / "paper" / "figures"
PRESENTATION = ROOT / "presentation" / "figures"
DATA = json.loads((ROOT / "figure_data.json").read_text(encoding="utf-8"))
COLORS = {
    "blue": "#2463A5", "navy": "#17365D", "green": "#2E7D32",
    "amber": "#D98C00", "red": "#C62828", "gray": "#777777",
    "light": "#EEF3F8", "ink": "#1D2733",
}


def setup():
    PAPER.mkdir(parents=True, exist_ok=True)
    PRESENTATION.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8.5,
        "axes.titlesize": 9.5, "axes.labelsize": 8.5,
        "pdf.fonttype": 42, "ps.fonttype": 42,
    })


def box(ax, xy, width, height, text, color, *, fontsize=8, lw=1.2):
    patch = FancyBboxPatch(xy, width, height, boxstyle="round,pad=0.025",
                           facecolor="white", edgecolor=color, linewidth=lw)
    ax.add_patch(patch)
    ax.text(xy[0] + width / 2, xy[1] + height / 2, text,
            ha="center", va="center", fontsize=fontsize, color=COLORS["ink"])
    return patch


def arrow(ax, start, end, color=None, style="-|>"):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle=style,
                                mutation_scale=10, linewidth=1.2,
                                color=color or COLORS["ink"]))


def save(fig, name):
    fig.savefig(PAPER / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(PAPER / f"{name}.png", dpi=220, bbox_inches="tight")
    shutil.copy2(PAPER / f"{name}.png", PRESENTATION / f"{name}.png")
    plt.close(fig)


def architecture():
    fig, ax = plt.subplots(figsize=(7.1, 3.2))
    ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
    box(ax, (0.1, 2.35), 1.8, 1.05, "Captured state +\nexogenous window", COLORS["navy"], fontsize=7.2)
    box(ax, (2.25, 2.35), 1.4, 1.05, "Coordinator", COLORS["blue"])
    box(ax, (4.2, 4.55), 1.7, 0.9, "Production branch\n(authoritative)", COLORS["green"])
    box(ax, (4.2, 2.55), 1.7, 0.9, "Mirror branch\n(same action)", COLORS["amber"])
    box(ax, (4.2, 0.55), 1.7, 0.9, "K alternatives\n(distinct actions)", COLORS["amber"])
    box(ax, (6.55, 4.55), 1.35, 0.9, "Token gateway", COLORS["green"])
    box(ax, (8.45, 4.55), 1.35, 0.9, "Authoritative\nenvironment", COLORS["green"])
    box(ax, (6.45, 1.50), 1.55, 1.35, "Virtual Actuator\nBoundary\nVIRTUAL_ONLY", COLORS["red"], fontsize=7.2)
    box(ax, (8.45, 2.25), 1.35, 1.05, "Evidence +\ncomparison", COLORS["blue"])
    arrow(ax, (1.8, 2.88), (2.25, 2.88));
    for y in (5.0, 3.0, 1.0): arrow(ax, (3.65, 2.88), (4.2, y))
    arrow(ax, (5.9, 5.0), (6.55, 5.0)); arrow(ax, (7.9, 5.0), (8.45, 5.0))
    arrow(ax, (5.9, 3.0), (6.55, 2.35), COLORS["red"])
    arrow(ax, (5.9, 1.0), (6.55, 2.0), COLORS["red"])
    arrow(ax, (7.9, 2.35), (8.45, 2.78)); arrow(ax, (9.12, 4.55), (9.12, 3.3))
    ax.text(8.65, 0.70, "Shadows hold no production credentials\nor authoritative mutation route",
            ha="center", va="center", color=COLORS["red"], fontsize=6.8)
    ax.set_title("Counterfactual Shadow Continuum: authoritative production and non-actuating branches")
    save(fig, "fig1_architecture")


def lifecycle():
    fig, ax = plt.subplots(figsize=(7.1, 2.3)); ax.set_xlim(0, 11); ax.set_ylim(0, 3); ax.axis("off")
    labels = ["Capture\nanchor", "Execute\nbranches", "Collect\nevidence",
              "Mirror\ncalibration", "Validity +\ncompleteness", "Trust gate"]
    colors = [COLORS["navy"], COLORS["blue"], COLORS["blue"], COLORS["amber"], COLORS["amber"], COLORS["red"]]
    xs = [0.1, 2.0, 3.9, 5.8, 7.7, 9.6]
    for i, (x, label, color) in enumerate(zip(xs, labels, colors)):
        box(ax, (x, 1.0), 1.3, 0.85, label, color, fontsize=7.5)
        if i < len(xs) - 1: arrow(ax, (x + 1.3, 1.42), (xs[i + 1], 1.42))
    ax.text(10.25, 0.55, "Learning disabled:\nvalidity not established", ha="center", va="center", color=COLORS["red"], fontsize=7.5)
    ax.set_title("Evidence lifecycle: evidence is admitted only after provenance, calibration, and trust checks")
    save(fig, "fig2_evidence_lifecycle")


def gate_a_yield():
    values = DATA["gate_a"]["complete_evidence_percent"]
    fig, ax = plt.subplots(figsize=(4.0, 2.7))
    bars = ax.bar(list(values), list(values.values()), color=[COLORS["green"], COLORS["blue"], COLORS["blue"], COLORS["amber"]])
    ax.set_ylim(0, 100); ax.set_ylabel("Complete requested-set evidence (%)")
    ax.set_title("Gate A warm K=2 short-run evidence yield")
    ax.tick_params(axis="x", rotation=18)
    ax.grid(axis="y", alpha=.25)
    for bar, value in zip(bars, values.values()):
        ax.text(bar.get_x() + bar.get_width()/2, value - 7, f"{value:.2f}%", ha="center", color="white", fontsize=8)
    fig.tight_layout(); save(fig, "fig3_gate_a_yield")


def delay():
    values = DATA["gate_a"]["delay_percent"]
    fig, ax = plt.subplots(figsize=(4.0, 2.7))
    x = list(range(len(values))); y = list(values.values())
    ax.plot(x, y, marker="o", linewidth=2, color=COLORS["red"])
    ax.set_xticks(x, list(values)); ax.set_ylim(-3, 103)
    ax.set_ylabel("Complete requested-set evidence (%)")
    ax.set_title("Sparse observed delay conditions (no interpolation)")
    ax.grid(alpha=.25)
    for xi, yi in zip(x, y): ax.annotate(f"{yi:.2f}%", (xi, yi), xytext=(0, 7), textcoords="offset points", ha="center")
    fig.tight_layout(); save(fig, "fig4_delay_sensitivity")


def gate_b():
    statuses = DATA["gate_b"]
    order = list(statuses)
    mapping = {"PASS": (COLORS["green"], "PASS"), "FAIL": (COLORS["red"], "FAIL"),
               "INCONCLUSIVE": (COLORS["amber"], "INC"), "NOT TESTED": (COLORS["gray"], "NT"),
               "NOT APPLICABLE": ("#B9B9B9", "N/A")}
    fig, ax = plt.subplots(figsize=(7.1, 1.9)); ax.set_xlim(-.5, 13.5); ax.set_ylim(0, 1.6); ax.axis("off")
    for i, row in enumerate(order):
        color, short = mapping[statuses[row]]
        rect = FancyBboxPatch((i-.42, .45), .84, .62, boxstyle="round,pad=.02", facecolor=color, edgecolor="white")
        ax.add_patch(rect); ax.text(i, .76, short, ha="center", va="center", color="white" if short != "N/A" else COLORS["ink"], fontsize=7, weight="bold")
        ax.text(i, .25, row, ha="center", va="center", fontsize=8)
    ax.set_title("Gate B containment outcomes: 8 PASS, 2 FAIL, 1 inconclusive, 1 not tested, 2 N/A")
    save(fig, "fig5_gate_b_matrix")


if __name__ == "__main__":
    setup(); architecture(); lifecycle(); gate_a_yield(); delay(); gate_b()
    print(json.dumps({"paper_figures": 5, "formats": ["pdf", "png"], "source": "figure_data.json"}))
