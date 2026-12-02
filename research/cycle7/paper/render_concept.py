"""Render the article's conceptual authority and evidence flow in grayscale."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


def render(output):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8,
                         "pdf.fonttype": 42, "ps.fonttype": 42})
    fig, ax = plt.subplots(figsize=(3.5, 4.0))
    ax.set(xlim=(-.2, 10.2), ylim=(0, 10)); ax.axis("off")
    boxes = [(3.2, 8.9, 3.6, .85, "Captured state\nanchor", False),
             (0, 7.1, 3, 1.0, "Production\nbranch", False),
             (3.5, 7.1, 3, 1.0, "Same-action\nmirror", True),
             (7, 7.1, 3, 1.0, "$K$ alternatives\n(distinct actions)", True),
             (0, 5.1, 3, 1.1, "Authoritative\nenvironment\nactuation allowed", False),
             (3.5, 5.1, 6.5, 1.1, "Virtual actuator boundary (VAB)\nnon-actuating branch actions", True),
             (1.2, 2.5, 7.6, 1.4, "Evidence admission\nprovenance, hash,\ncompleteness, deadline checks", False),
             (1.2, .3, 7.6, 1.3, "trust gate (closed in this study)\npolicy promotion blocked", False)]
    for x,y,w,h,label,model in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.035",facecolor="0.96" if model else "white",
                                   edgecolor="0.3" if model else "0.1",linewidth=1.0 if model else 1.3,linestyle="--" if model else "-"))
        ax.text(x+w/2,y+h/2,label,ha="center",va="center",fontsize=7.0)
    arrows = [((5,8.9),(1.5,8.1)),((5,8.9),(5,8.1)),((5,8.9),(8.5,8.1)),
              ((1.5,7.1),(1.5,6.2)),((5,7.1),(5,6.2)),((8.5,7.1),(8.5,6.2)),
              ((1.5,5.1),(2.7,3.9)),((6.75,5.1),(6.75,3.9)),((5,2.5),(5,1.6))]
    for start,end in arrows:
        ax.annotate("",xy=end,xytext=start,arrowprops={"arrowstyle":"->","linewidth":1.0,"color":"0.2"})
    assert len(boxes) == 8 and len(arrows) == 9
    fig.tight_layout(pad=.25)
    fig.savefig(output,bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    render(parser.parse_args().output)
