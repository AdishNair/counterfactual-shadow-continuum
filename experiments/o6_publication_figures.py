"""Reflow the existing lifecycle diagram at its printed IEEE column width."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


def lifecycle(output):
    plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42})
    output = Path(output)
    output.mkdir(exist_ok=False)
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.set(xlim=(0, 3.45), ylim=(0, 2.25))
    ax.axis("off")
    positions = [(0.03, 1.4), (1.21, 1.4), (2.39, 1.4), (2.39, .55), (1.21, .55), (.03, .55)]
    labels = ["Capture\nanchor", "Execute\nbranches", "Collect\nevidence", "Mirror\ndiscrepancy", "Validity +\ncompleteness", "Trust gate"]
    assert len(positions) == len(labels) == 6
    for i, ((x, y), label) in enumerate(zip(positions, labels)):
        colour = "#a62525" if i == 5 else "#2463a5"
        ax.add_patch(FancyBboxPatch((x, y), 1, .55, boxstyle="round,pad=.015", facecolor="white", edgecolor=colour))
        ax.text(x + .5, y + .275, label, fontsize=8, ha="center", va="center")
        if i:
            px, py = positions[i - 1]
            start, end = ((px + 1, py + .275), (x, y + .275)) if i < 3 else (((px + .5, py), (x + .5, y + .55)) if i == 3 else ((px, py + .275), (x + 1, y + .275)))
            ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=9, color="#333333"))
    ax.text(1.725, .15, "Policy promotion blocked (Decision D)", ha="center", va="center", fontsize=8, color="#a62525")
    fig.subplots_adjust(left=.005, right=.995, top=.995, bottom=.005)
    for extension in ("pdf", "png"):
        target = output / ("fig2_evidence_lifecycle_o6." + extension)
        fig.savefig(target, dpi=200)
        assert target.stat().st_size > 1000
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    lifecycle(parser.parse_args().output)
