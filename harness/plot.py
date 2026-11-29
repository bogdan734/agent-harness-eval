import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from harness.experiments import MODELS, RESULTS, VARIANTS

COLORS = ("#B08A30", "#0891B2", "#8B5CF6", "#E0677A")  # checked for colour-blind separation
SURFACE, INK, MUTED, GRID = "#0D0A1A", "#F5EFE6", "#A39FCB", "#221B45"


def figure(summary: dict, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=200, facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    width = 0.8 / len(VARIANTS)
    for k, (variant, color) in enumerate(zip(VARIANTS, COLORS, strict=True)):
        xs, rates, low, high = [], [], [], []
        for i, model in enumerate(MODELS):
            s = summary[model][variant]
            xs.append(i + (k - (len(VARIANTS) - 1) / 2) * width)
            rates.append(100 * s["rate"])
            low.append(100 * (s["rate"] - s["ci"][0]))
            high.append(100 * (s["ci"][1] - s["rate"]))
        ax.bar(xs, rates, width - 0.03, color=color, label=variant, zorder=2)
        ax.errorbar(xs, rates, yerr=[low, high], fmt="none", ecolor=MUTED, elinewidth=1, capsize=3, zorder=3)
        for x, r in zip(xs, rates, strict=True):
            ax.text(x, 2, f"{r:.0f}%", ha="center", color=INK, fontsize=8, zorder=4)
    ax.set_xticks(range(len(MODELS)), list(MODELS))
    ax.set_ylim(0, 100)
    ax.set_ylabel("tasks solved, hidden tests pass (%)", color=MUTED)
    ax.tick_params(colors=MUTED, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.legend(frameon=False, labelcolor=INK, fontsize=8, loc="upper right")
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, facecolor=SURFACE)
    plt.close(fig)


def main(argv: Sequence[str] | None = None) -> int:
    argparse.ArgumentParser(prog="python -m harness.plot", description="Draw assets/pass_rate.png.").parse_args(argv)
    summary = json.loads(RESULTS.read_text())["summary"]
    figure(summary, Path("assets/pass_rate.png"))
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
