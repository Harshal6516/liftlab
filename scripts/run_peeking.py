"""Simulate daily peeking at A/B tests with no real effect. Writes to RESULTS.md and a chart.

Usage: python scripts/run_peeking.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from liftlab.formatting import markdown_table
from liftlab.results import write_section
from liftlab.sequential import PeekingResult, obf_boundaries, peeking_study

ROOT = Path(__file__).parent.parent
COMMAND = "uv run python scripts/run_peeking.py"
CHART = Path("reports/figures/peeking.png")
N_SIMS, N_DAYS, USERS_PER_DAY = 10_000, 14, 1000

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
ORANGE, BLUE = "#f47230", "#257de0"


def draw_chart(result: PeekingResult, path: Path) -> None:
    days = np.arange(1, N_DAYS + 1)
    plt.rcParams["font.family"] = "sans-serif"
    fig, ax = plt.subplots(figsize=(9, 5), dpi=160)

    ax.axhline(5, color=MUTED, linewidth=1, linestyle=(0, (4, 3)), zorder=1)
    ax.text(7, 5.4, "5% target", color=MUTED, fontsize=10)
    for by_day, color, label in [
        (result.naive_by_day, ORANGE, "Stop at first p < 0.05"),
        (result.obf_by_day, BLUE, "Stop at O'Brien-Fleming limit"),
    ]:
        percent = 100 * by_day
        ax.plot(days, percent, color=color, linewidth=2, solid_capstyle="round", zorder=3)
        ax.plot(days[-1], percent[-1], "o", color=color, markersize=8, zorder=4, clip_on=False)
        ax.annotate(
            f"{percent[-1]:.1f}%\n{label}",
            (days[-1], percent[-1]),
            xytext=(10, 0),
            textcoords="offset points",
            va="center",
            color=INK,
            fontsize=10,
            annotation_clip=False,
        )

    fig.text(
        0.07, 0.93, "Checking daily and stopping early creates false winners",
        color=INK, fontsize=14, fontweight="bold",
    )  # fmt: skip
    fig.text(
        0.07, 0.875,
        f"Share of {N_SIMS:,} simulated tests with no real effect that declared a winner",
        color=MUTED, fontsize=10.5,
    )  # fmt: skip
    ax.set_xlabel("Day of the test", color=MUTED)
    ax.set_xticks(days)
    ax.set_xlim(0.8, N_DAYS + 0.1)
    ax.set_ylim(0, 25)
    ax.yaxis.set_major_formatter(lambda value, _: f"{value:.0f}%")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    fig.subplots_adjust(left=0.07, right=0.74, top=0.83, bottom=0.12)

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    result = peeking_study(n_sims=N_SIMS, n_days=N_DAYS, users_per_day=USERS_PER_DAY)
    limits = obf_boundaries(N_DAYS)
    draw_chart(result, ROOT / CHART)
    write_section(
        "peeking",
        f"Simulation: {N_SIMS:,} tests with no real effect, {N_DAYS} days, {USERS_PER_DAY:,} new "
        "customers per arm per day, 10% base rate. Every winner here is a false one.\n\n"
        + markdown_table(
            ["Stopping rule", "False-positive rate"],
            [
                [f"Check once, on day {N_DAYS}", f"{result.fixed_fpr:.1%}"],
                ["Check daily, stop at the first p < 0.05", f"{result.naive_fpr:.1%}"],
                ["Check daily, stop at the O'Brien-Fleming limit", f"{result.obf_fpr:.1%}"],
            ],
        )
        + f"\n\nThe O'Brien-Fleming limit on |z| falls from {limits[0]:.2f} on day 1 to "
        f"{limits[N_DAYS // 2 - 1]:.2f} on day {N_DAYS // 2} and {limits[-1]:.2f} on day "
        f"{N_DAYS}; the usual limit is 1.96.\n\n![False winners by day]({CHART.as_posix()})",
        COMMAND,
        ROOT / "RESULTS.md",
    )
    print("RESULTS.md and chart updated")


if __name__ == "__main__":
    main()
