"""Read the Hillstrom email test and write the results to RESULTS.md.

Usage: python scripts/run_readout.py   (needs: python -m data.download hillstrom)
"""

from pathlib import Path

import pandas as pd

from liftlab.experiment import (
    bh_correct,
    bootstrap_ci,
    cuped,
    proportion_effect,
    recommend,
    segment_effects,
    simulate_aa,
    srm_check,
    welch_effect,
)
from liftlab.metrics import SEGMENT_COLUMNS, connect
from liftlab.results import write_section

ROOT = Path(__file__).parent.parent
COMMAND = "uv run python scripts/run_readout.py"
EMAILS = {"mens": "Men's email", "womens": "Women's email"}


def markdown_table(header: list[str], rows: list[list[str]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def points(value: float) -> str:
    return f"{100 * value:+.2f} pp"


def dollars(value: float) -> str:
    return f"{'-' if value < 0 else '+'}${abs(value):.2f}"


def save(name: str, body: str) -> None:
    write_section(name, body, COMMAND, ROOT / "RESULTS.md")


def main() -> None:
    with connect(ROOT / "data" / "raw" / "hillstrom.csv") as con:
        df = con.sql("SELECT * FROM hillstrom").df()
    arms = {arm: group for arm, group in df.groupby("arm")}
    control = arms["control"]

    counts = {arm: len(group) for arm, group in arms.items()}
    srm = srm_check(list(counts.values()), [1, 1, 1])
    sizes = ", ".join(f"{arm} {n:,}" for arm, n in counts.items())
    save(
        "srm_hillstrom",
        f"Arm sizes: {sizes}. Planned split: equal thirds.\n\n"
        f"Chi-square {srm.statistic:.3f}, p = {srm.p_value:.3f}: "
        f"**{'passed' if srm.passed else 'FAILED'}** (fails below p = 0.001).",
    )

    rows = []
    for arm, label in EMAILS.items():
        for metric in ("visit", "conversion", "spend"):
            treated, untreated = arms[arm][metric].to_numpy(), control[metric].to_numpy()
            is_spend = metric == "spend"
            effect = (welch_effect if is_spend else proportion_effect)(treated, untreated)
            show = dollars if is_spend else points
            boot = "–"
            if is_spend:
                boot = " to ".join(map(show, bootstrap_ci(treated, untreated)))
            interval = f"{show(effect.ci_low)} to {show(effect.ci_high)}"
            p_value = f"{effect.p_value:.2g}"
            verdict = recommend(srm, effect).split(":")[0]
            rows.append([label, metric, show(effect.estimate), interval, boot, p_value, verdict])
    save(
        "effects_hillstrom",
        "Effect per customer against no email. Spend is in US dollars; pp = percentage points.\n\n"
        + markdown_table(
            ["Email", "Metric", "Effect", "95% CI", "Bootstrap 95% CI", "p", "Verdict"], rows
        ),
    )

    rows = []
    for arm, label in EMAILS.items():
        both = df[df["arm"].isin([arm, "control"])]
        plain = welch_effect(arms[arm]["spend"].to_numpy(), control["spend"].to_numpy())
        adjusted = cuped(both["spend"], both["history"], both["arm"] == arm)
        inside = plain.ci_low <= adjusted.effect.estimate <= plain.ci_high
        rows.append(
            [
                label,
                f"{dollars(plain.estimate)} ({dollars(plain.ci_low)} to {dollars(plain.ci_high)})",
                f"{dollars(adjusted.effect.estimate)} ({dollars(adjusted.effect.ci_low)} to "
                f"{dollars(adjusted.effect.ci_high)})",
                f"{adjusted.variance_reduction:.3%}",
                f"{both['spend'].corr(both['history']):.3f}",
                str(inside).lower(),
            ]
        )
    save(
        "cuped_hillstrom",
        "Effect on spend per customer against no email, before and after adjusting for "
        "`history` (spend in the year before the test).\n\n"
        + markdown_table(
            [
                "Email",
                "Plain effect (95% CI)",
                "CUPED effect (95% CI)",
                "Variance removed",
                "Correlation of spend with history",
                "inside_plain_ci",
            ],
            rows,
        ),
    )

    # Correct once across every email and segment, because we look at all of them together.
    segments = pd.concat(
        [
            segment_effects(df, column, arm, "conversion").assign(column=column, arm=arm)
            for arm in EMAILS
            for column in SEGMENT_COLUMNS
        ],
        ignore_index=True,
    )
    segments["p_adj"], segments["significant"] = bh_correct(segments["p_value"])
    before, after = int((segments["p_value"] < 0.05).sum()), int(segments["significant"].sum())
    save(
        "segments_hillstrom",
        f"Effect on conversion inside {len(segments)} email-segment pairs, with one "
        f"Benjamini-Hochberg correction across all of them. Significant before correction: "
        f"{before}; after: {after}.\n\n"
        "A significant segment next to a non-significant one does not prove that the two "
        "segments respond differently.\n\n"
        + markdown_table(
            ["Email", "Segment", "Effect", "95% CI (uncorrected)", "Adjusted p", "Significant"],
            [
                [
                    EMAILS[row.arm],
                    f"{row.column} = {row.segment}",
                    points(row.estimate),
                    f"{points(row.ci_low)} to {points(row.ci_high)}",
                    f"{row.p_adj:.2g}",
                    "yes" if row.significant else "no",
                ]
                for row in segments.itertuples()
            ],
        ),
    )

    save(
        "aa_check",
        f"Simulation: 10,000 A/A tests with no real effect, 10,000 customers per arm. "
        f"False-positive rate: **{simulate_aa():.1%}** (expected about 5%; the tests fail "
        f"outside 4-6%).",
    )
    print("RESULTS.md updated")


if __name__ == "__main__":
    main()
