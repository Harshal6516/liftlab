"""Was the Hillstrom test big enough, and should each email ship? Writes to RESULTS.md.

Usage: python scripts/run_planning.py   (needs: python -m data.download hillstrom)
"""

from pathlib import Path

from liftlab.decision import HILLSTROM_METRICS, decide
from liftlab.experiment import cuped, proportion_effect, srm_check, welch_effect
from liftlab.formatting import markdown_table, points
from liftlab.metrics import connect
from liftlab.planning import mde_proportions, sample_size_proportions, sample_size_with_cuped
from liftlab.results import write_section

ROOT = Path(__file__).parent.parent
COMMAND = "uv run python scripts/run_planning.py"
EMAILS = {"mens": "Men's email", "womens": "Women's email"}


def main() -> None:
    with connect(ROOT / "data" / "raw" / "hillstrom.csv") as con:
        df = con.sql("SELECT * FROM hillstrom").df()
    arms = {arm: group for arm, group in df.groupby("arm")}
    control = arms["control"]
    srm = srm_check([len(group) for group in arms.values()], [1, 1, 1])
    baseline = control["conversion"].mean()
    smallest_arm = min(len(group) for group in arms.values())
    mde = mde_proportions(baseline, smallest_arm)

    planning_rows, decision_blocks = [], []
    for arm, label in EMAILS.items():
        effects = {
            spec.name: (welch_effect if spec.name == "spend" else proportion_effect)(
                arms[arm][spec.name].to_numpy(), control[spec.name].to_numpy()
            )
            for spec in HILLSTROM_METRICS
        }
        both = df[df["arm"].isin([arm, "control"])]
        reduction = cuped(
            both["conversion"], both["history"], both["arm"] == arm
        ).variance_reduction
        needed = sample_size_proportions(baseline, effects["conversion"].estimate)
        planning_rows.append(
            [
                label,
                points(effects["conversion"].estimate),
                f"{needed:,}",
                f"{sample_size_with_cuped(needed, reduction):,}",
                f"{min(len(arms[arm]), len(control)):,}",
            ]
        )

        guardrails = {
            spec.name: (spec, effects[spec.name])
            for spec in HILLSTROM_METRICS
            if spec.role == "guardrail"
        }
        decision = decide(srm, effects["conversion"], guardrails)
        reasons = "\n".join(f"- {reason}" for reason in decision.reasons)
        decision_blocks.append(f"**{label}: {decision.verdict}**\n\n{reasons}")

    write_section(
        "planning_hillstrom",
        f"Was Hillstrom big enough? With {smallest_arm:,} customers in the smallest arm and a "
        f"{baseline:.2%} baseline, it could reliably detect a rise in conversion of "
        f"**{points(mde)}** or more (80% power, 5% significance).\n\n"
        + markdown_table(
            [
                "Email",
                "Observed effect on conversion",
                "Customers per arm to detect it",
                "Same, with CUPED",
                "Customers per arm in the test",
            ],
            planning_rows,
        )
        + "\n\nJudge the design by the detectable rise above. The table uses effects seen in this "
        "same test, so it helps size a follow-up test but does not prove this one was well sized.",
        COMMAND,
        ROOT / "RESULTS.md",
    )
    write_section(
        "decision_hillstrom",
        "Primary metric: conversion. Guardrails: spend per customer and visits. Conversion and "
        "visits are shown as rates (0.01 = 1 percentage point); spend is in US dollars.\n\n"
        + "\n\n".join(decision_blocks)
        + "\n\nHillstrom has no unsubscribe data, a guardrail a real email test would need.",
        COMMAND,
        ROOT / "RESULTS.md",
    )
    print("RESULTS.md updated")


if __name__ == "__main__":
    main()
