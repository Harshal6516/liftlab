"""Compare targeting strategies by profit at a fixed budget. Writes to RESULTS.md.

Usage: python scripts/run_roi.py   (needs: python scripts/run_uplift.py --dataset hillstrom)
"""

from pathlib import Path

import numpy as np
import pandas as pd

from liftlab.formatting import markdown_table
from liftlab.results import write_section
from liftlab.roi import (
    compare_binned_strategies,
    compare_strategies,
    email_campaign,
    profit_draws,
    strategy_scores,
)

ROOT = Path(__file__).parent.parent
BUDGET, COST, MARGIN = 50_000, 10, 2_500  # rupees; cost and margin are assumptions
N_BOOT = 2000
CRITEO_AUDIENCE = 100_000
LABELS = {
    "uplift": "Highest uplift (X-learner)",
    "likely_buyers": "Likely buyers",
    "everyone": "Everyone",
    "random": "Random customers",
}


def rupees(value: float) -> str:
    return f"{'-' if value < 0 else ''}₹{abs(value):,.0f}"


def main() -> None:
    saved = pd.read_parquet(ROOT / "artifacts" / "hillstrom_test_scores.parquet")
    df = email_campaign(saved, "mens")
    settings = (BUDGET, COST, MARGIN)
    draws = {
        strategy: profit_draws(
            strategy_scores(df, strategy),
            df["treated"],
            df["conversion"],
            *settings,
            strategy,
            N_BOOT,
        )
        for strategy in LABELS
    }
    results = compare_strategies(df, *settings, n_boot=N_BOOT)
    random_profit = next(r.profit_mean for r in results if r.strategy == "random")

    rows = []
    for r in results:
        versus = "–"
        if r.strategy != "random":
            low, high = np.quantile(draws[r.strategy] - draws["random"], [0.025, 0.975])
            versus = f"{rupees(r.profit_mean - random_profit)} ({rupees(low)} to {rupees(high)})"
        over = " (over budget)" if r.spend > BUDGET else ""
        rows.append(
            [
                LABELS[r.strategy],
                f"{r.n_targeted:,}",
                f"{rupees(r.spend)}{over}",
                f"{r.incremental_conversions:.1f}",
                f"{rupees(r.profit_mean)} ({rupees(r.profit_low)} to {rupees(r.profit_high)})",
                versus,
            ]
        )
    write_section(
        "roi_fixed_budget",
        f"Men's email, {len(df):,} test customers. Budget {rupees(BUDGET)}, cost per contact "
        f"{rupees(COST)}, profit per extra sale before contact costs {rupees(MARGIN)}. The cost "
        "and the profit per sale are assumptions, not Hillstrom data.\n\n"
        + markdown_table(
            [
                "Who is contacted",
                "Customers",
                "Spend",
                "Extra sales",
                "Profit (95% range)",
                "Profit versus random (95% range)",
            ],
            rows,
        )
        + '\n\n"Everyone" ignores the budget, so compare it with the others by profit per rupee, '
        "not by total profit.",
        "uv run python scripts/run_roi.py",
        ROOT / "RESULTS.md",
    )
    write_criteo()
    print("RESULTS.md updated")


def write_criteo() -> None:
    bins = pd.read_parquet(ROOT / "artifacts" / "criteo_test_bins.parquet")
    results = compare_binned_strategies(bins, CRITEO_AUDIENCE, BUDGET, COST, MARGIN)
    rows = [
        [
            LABELS[r.strategy],
            f"{r.n_targeted:,}",
            rupees(r.spend) + (" (over budget)" if r.spend > BUDGET else ""),
            f"{r.incremental_conversions:.1f}",
            f"{rupees(r.profit_mean)} ({rupees(r.profit_low)} to {rupees(r.profit_high)})",
        ]
        for r in results
    ]
    write_section(
        "roi_fixed_budget_criteo",
        f"Criteo ads, same inputs, for an audience of {CRITEO_AUDIENCE:,}. Effects are measured on "
        "4.2 million held-out users. Criteo altered the data before publishing it, so compare the "
        "strategies and do not read the sales as real campaign figures.\n\n"
        + markdown_table(
            ["Who is contacted", "Customers", "Spend", "Extra sales", "Profit (95% range)"], rows
        ),
        "uv run python scripts/run_roi.py",
        ROOT / "RESULTS.md",
    )


if __name__ == "__main__":
    main()
