"""LiftLab app. Reads saved artifacts only: it never trains models or opens the raw data."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from pandas.api.types import is_numeric_dtype
from scipy.stats import fisher_exact

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from liftlab.decision import MetricSpec, decide  # noqa: E402
from liftlab.experiment import (  # noqa: E402
    Effect,
    bootstrap_ci,
    cuped,
    proportion_effect,
    segment_effects,
    srm_check,
    welch_effect,
)
from liftlab.planning import (  # noqa: E402
    days_needed,
    sample_size_proportions,
    sample_size_with_cuped,
)
from liftlab.roi import (  # noqa: E402
    ProfitResult,
    campaign_bins,
    compare_binned_strategies,
    compare_strategies,
    email_campaign,
    gain_curve,
)

ARTIFACTS = ROOT / "artifacts"
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
MAX_SEGMENTS = 20
NO_TOOLBAR = {"displayModeBar": False}

CRITEO = "Criteo: online ads"
CAMPAIGNS = {
    CRITEO: None,
    "Hillstrom: men's email": "mens",
    "Hillstrom: women's email": "womens",
}
CRITEO_AUDIENCE = 100_000
STRATEGY_LABELS = {
    "uplift": "Highest uplift",
    "likely_buyers": "Likely buyers",
    "everyone": "Everyone",
    "random": "Random customers",
}


# ---------- Loading ----------


@st.cache_data
def load_sample() -> pd.DataFrame:
    return pd.read_csv(ARTIFACTS / "hillstrom_sample.csv")


def read_upload(file) -> pd.DataFrame | None:
    """The uploaded table, or None after showing what is wrong with it."""
    try:
        df = pd.read_csv(file)
        if len(df.columns) == 1 and ";" in str(df.columns[0]):
            file.seek(0)
            df = pd.read_csv(file, sep=";")
    except (ValueError, UnicodeError):  # includes pandas' empty-file and parser errors
        st.error("This file could not be read. Please upload a CSV file with a header row.")
        return None
    if df.empty:
        st.error("This file has no rows. Please upload a CSV file with one row per customer.")
        return None
    for column in df:
        # True/False outcomes become 1/0; blanks stay blank.
        if df[column].notna().any() and df[column].dropna().isin([True, False]).all():
            df[column] = df[column].astype(float)
    return df.replace([np.inf, -np.inf], np.nan)


@st.cache_data
def load_campaign(name: str) -> tuple[pd.DataFrame | None, pd.DataFrame, int]:
    """Customers (small campaigns only), binned rankings, and the audience size."""
    email = CAMPAIGNS[name]
    if email is None:
        return None, pd.read_parquet(ARTIFACTS / "criteo_test_bins.parquet"), CRITEO_AUDIENCE
    saved = pd.read_parquet(ARTIFACTS / "hillstrom_test_scores.parquet")
    customers = email_campaign(saved, email)
    return customers, campaign_bins(customers, n_bins=100), len(customers)


@st.cache_data
def campaign_results(name: str, budget: float, cost: float, margin: float) -> list[ProfitResult]:
    customers, bins, audience = load_campaign(name)
    if customers is None:
        return compare_binned_strategies(bins, audience, budget, cost, margin)
    return compare_strategies(customers, budget, cost, margin, n_boot=500)


# ---------- Small helpers ----------


def is_rate(values: pd.Series) -> bool:
    return bool(values.isin([0, 1]).all())


def show_number(value: float, rate: bool) -> str:
    return f"{100 * value:+.2f} points" if rate else f"{value:+.3f}"


def show_interval(low: float, high: float, rate: bool) -> str:
    return f"{show_number(low, rate).removesuffix(' points')} to {show_number(high, rate)}"


def rupees(value: float) -> str:
    return f"{'-' if value < 0 else ''}₹{abs(value):,.0f}"


def style_chart(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 10, "r": 10, "t": 10, "b": 10},
        plot_bgcolor="white",
        paper_bgcolor="white",
        font={"color": INK, "size": 13},
        legend={"orientation": "h", "y": 1.12, "x": 0},
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, title_font_color=MUTED)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, title_font_color=MUTED)
    return fig


def index_of(options: list, preferred: list) -> int:
    """Position of the first preferred option, or 0."""
    return next((options.index(name) for name in preferred if name in options), 0)


def recognise(options: list, names: tuple) -> int | None:
    """Position of the first option with a known name, ignoring case, or None."""
    lowered = [str(option).strip().lower() for option in options]
    return next((lowered.index(name) for name in names if name in lowered), None)


# ---------- Tab 1: read an experiment ----------


def choose_columns(df: pd.DataFrame, is_sample: bool) -> dict | None:
    """Ask which column is which. None after showing an error or asking for a choice."""
    numeric = [c for c in df if is_numeric_dtype(df[c])]
    arm_options = [c for c in df if df[c].nunique() <= MAX_SEGMENTS]
    if not arm_options:
        st.error("No column looks like a test group. One column must say which arm each row is in.")
        return None

    left, middle, right = st.columns(3)
    # A wrong guess here would give a confident decision about the wrong comparison, so ask.
    arm = left.selectbox(
        "Column with the test group",
        arm_options,
        recognise(arm_options, ("arm", "group", "variant", "treatment")),
        key="arm",
        placeholder="Choose a column",
    )
    if arm is None:
        st.info("Choose which column holds the test group: the arm each customer was put in.")
        return None
    arms = sorted(df[arm].dropna().unique().tolist(), key=str)
    if len(arms) < 2:
        st.error(f"The column '{arm}' needs at least two arms to compare; it has {len(arms)}.")
        return None
    outcomes = [c for c in numeric if c != arm]
    if not outcomes:
        st.error("There is no numeric outcome column, such as 0/1 for bought or an amount spent.")
        return None

    control = middle.selectbox(
        "Control arm",
        arms,
        recognise(arms, ("control", "a", "0", "0.0")),
        key="control",
        placeholder="Choose an arm",
    )
    if control is None:
        st.info("Choose which arm is the control: the customers who did not get the change.")
        return None
    others = [a for a in arms if a != control]
    treatment = right.selectbox(
        "Treatment arm", arms, index_of(arms, ["mens", *others]), key="treatment"
    )
    if treatment == control:
        st.error("Choose a treatment arm that is different from the control arm.")
        return None

    rates = [c for c in outcomes if is_rate(df[c].dropna())]
    primary_guess = "visit" if is_sample else rates[0] if len(rates) == 1 else None
    primary = left.selectbox(
        "Main outcome (higher is better)",
        outcomes,
        None if primary_guess is None else outcomes.index(primary_guess),
        key="primary",
        placeholder="Choose an outcome",
    )
    if primary is None:
        st.info("Choose the main outcome: the result the test was meant to improve.")
        return None
    possible = [c for c in outcomes if c != primary]
    guardrails = middle.multiselect(
        "Guardrails: outcomes that must not get worse",
        possible,
        [c for c in ("conversion", "spend") if is_sample and c in possible],
        key="guardrails",
    )
    before = right.selectbox(
        "Same customers before the test (for CUPED)",
        ["None", *possible],
        index_of(["None", *possible], ["history"] if is_sample else []),
        key="before",
        help="A number measured before the test began, such as last year's spending.",
    )
    segment_options = [c for c in df if c != arm and 2 <= df[c].nunique() <= MAX_SEGMENTS]
    segment = left.selectbox(
        "Break down by",
        ["None", *segment_options],
        index_of(["None", *segment_options], ["channel"] if is_sample else []),
        key="segment",
    )
    planned_share = middle.number_input(
        "Planned share in treatment, of these two arms (%)", 1, 99, 50, key="planned_share"
    )
    lower_is_better = right.multiselect(
        "Guardrails where lower is better",
        guardrails,
        key="lower_is_better",
        help="For example, unsubscribes or complaints.",
    )
    return {
        "arm": arm,
        "control": control,
        "treatment": treatment,
        "primary": primary,
        "guardrails": guardrails,
        "lower_is_better": lower_is_better,
        "before": None if before == "None" else before,
        "segment": None if segment == "None" else segment,
        "planned_share": planned_share / 100,
    }


def warn_about_blanks(name: str, blank: pd.Series, is_treated: pd.Series) -> None:
    """Explain rows left out of one outcome, and whether that could bias the result."""
    if not blank.any():
        return
    st.warning(
        f"**{name}** is blank in {blank.sum():,} rows, which are left out of its result. "
        "If a blank means zero, put 0 in the file and upload it again."
    )
    counts = [
        [int((blank & arm).sum()), int((~blank & arm).sum())] for arm in (is_treated, ~is_treated)
    ]
    if fisher_exact(counts).pvalue < 0.001:
        st.error(
            f"**{name}** is blank more often in one arm than the other, so its result may be "
            "misleading. Find out why before you use it."
        )


def show_experiment(df: pd.DataFrame, chosen: dict) -> None:
    if unassigned := int(df[chosen["arm"]].isna().sum()):
        st.warning(f"{unassigned:,} rows have no test group and were left out.")
    rows = df[df[chosen["arm"]].isin([chosen["control"], chosen["treatment"]])]
    is_treated = rows[chosen["arm"]] == chosen["treatment"]

    # Check the split on everyone assigned. Leaving out blanks first could hide a broken split.
    share = chosen["planned_share"]
    n_treated, n_control = int(is_treated.sum()), int((~is_treated).sum())
    srm = srm_check([n_treated, n_control], [share, 1 - share])

    effects: dict[str, Effect] = {}
    table = []
    for name in [chosen["primary"], *chosen["guardrails"]]:
        blank = rows[name].isna()
        y_t = rows.loc[is_treated & ~blank, name].to_numpy(float)
        y_c = rows.loc[~is_treated & ~blank, name].to_numpy(float)
        if min(len(y_t), len(y_c)) < 2:
            st.error(f"Each arm needs at least two customers with a value for '{name}'.")
            return
        warn_about_blanks(name, blank, is_treated)
        rate = is_rate(rows[name].dropna())
        effect = effects[name] = (proportion_effect if rate else welch_effect)(y_t, y_c)
        table.append(
            {
                "Outcome": name,
                "Control": f"{y_c.mean():.2%}" if rate else f"{y_c.mean():.3f}",
                "Treatment": f"{y_t.mean():.2%}" if rate else f"{y_t.mean():.3f}",
                "Effect": show_number(effect.estimate, rate),
                "95% interval": show_interval(effect.ci_low, effect.ci_high, rate),
                "Bootstrap interval": "–"
                if rate
                else show_interval(*bootstrap_ci(y_t, y_c, n_boot=1000), rate),
                "p-value": f"{effect.p_value:.2g}",
            }
        )

    guardrails = {}
    for name in chosen["guardrails"]:
        direction = "decrease" if name in chosen["lower_is_better"] else "increase"
        guardrails[name] = (MetricSpec(name, "guardrail", direction), effects[name])
    decision = decide(srm, effects[chosen["primary"]], guardrails)

    st.subheader("Decision")
    kind = {"Ship": st.success, "Keep running": st.warning}
    kind.get(decision.verdict.split(":")[0], st.error)(f"**{decision.verdict}**")
    # Each reason ends with raw numbers in brackets; the table below shows them more readably.
    reasons = [reason.split(" (+")[0].split(" (-")[0] for reason in decision.reasons]
    st.markdown("\n".join(f"- {reason[0].upper()}{reason[1:]}" for reason in reasons))

    st.subheader("Was the split healthy?")
    verdict = "passed" if srm.passed else "**failed**: do not trust the results below"
    st.markdown(
        f"Sample-ratio check (SRM) {verdict}. {n_treated:,} customers in treatment and "
        f"{n_control:,} in control, p = {srm.p_value:.3g}. It fails below 0.001."
    )

    st.subheader("Effects")
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")

    # A blank in an optional column only affects the part of the page that uses that column.
    known = rows.dropna(subset=chosen["primary"])
    if chosen["before"]:
        show_cuped(known, is_treated[known.index], chosen, effects[chosen["primary"]])
    if chosen["segment"]:
        labelled = known.dropna(subset=chosen["segment"])
        show_segments(labelled, is_treated[labelled.index], chosen)
        if unlabelled := len(known) - len(labelled):
            st.caption(
                f"{unlabelled:,} customers with no {chosen['segment']} are not in this table."
            )


def show_cuped(clean: pd.DataFrame, is_treated: pd.Series, chosen: dict, plain: Effect) -> None:
    st.subheader("Less noise with CUPED")
    result = cuped(clean[chosen["primary"]], clean[chosen["before"]], is_treated)
    if result.note:
        st.info(result.note)
        return
    rate = is_rate(clean[chosen["primary"]])
    st.markdown(
        f"Adjusting for **{chosen['before']}** removed **{result.variance_reduction:.2%}** of the "
        f"noise in {chosen['primary']}.\n"
        f"- 95% interval before: {show_interval(plain.ci_low, plain.ci_high, rate)}\n"
        f"- 95% interval after: "
        f"{show_interval(result.effect.ci_low, result.effect.ci_high, rate)}"
    )
    st.caption("Only valid if this column was measured before the test began.")


def show_segments(clean: pd.DataFrame, is_treated: pd.Series, chosen: dict) -> None:
    primary = chosen["primary"]
    st.subheader(f"Effect on {primary} by {chosen['segment']}")
    data = pd.DataFrame(
        {
            "arm": np.where(is_treated, "treatment", "control"),
            "segment": clean[chosen["segment"]].astype(str).to_numpy(),
            "metric": clean[primary].to_numpy(float),
        }
    )
    rate = is_rate(data["metric"])
    result = segment_effects(data, "segment", "treatment", "metric")
    table = [
        {
            "Segment": row.segment,
            "Customers": f"{row.n_t + row.n_c:,}",
            "Effect": row.note or show_number(row.estimate, rate),
            "95% interval": "–" if row.note else show_interval(row.ci_low, row.ci_high, rate),
            "Adjusted p-value": "–" if row.note else f"{row.p_adj:.2g}",
            "Clear effect?": "yes" if row.significant else "no",
        }
        for row in result.itertuples()
    ]
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")
    st.caption(
        "p-values are corrected for checking several segments (Benjamini–Hochberg). A clear effect "
        "in one segment and not in another does not prove that the two differ."
    )


def plan_a_test() -> None:
    with st.expander("Plan a test: how many customers, and how long?"):
        columns = st.columns(4)
        baseline = columns[0].number_input(
            "Current rate (%)", 0.0, 100.0, 10.0, 0.5, key="plan_baseline"
        )
        mde = columns[1].number_input(
            "Smallest rise worth finding (points)", 0.0, 100.0, 1.0, 0.1, key="plan_mde"
        )
        traffic = columns[2].number_input(
            "New customers per day, both arms", 1, None, 5000, key="plan_traffic"
        )
        reduction = columns[3].number_input(
            "Noise removed by CUPED (%)", 0.0, 99.0, 0.0, 1.0, key="plan_cuped"
        )
        try:
            n = sample_size_proportions(baseline / 100, mde / 100)
        except ValueError:
            st.error(
                "The current rate must be above 0% and the rise above 0 points, and together "
                "they cannot pass 100%."
            )
            return
        n = sample_size_with_cuped(n, reduction / 100)
        left, right = st.columns(2)
        left.metric("Customers per arm", f"{n:,}")
        right.metric("Days needed", f"{days_needed(n, 2, int(traffic)):,}")
        st.caption("For an 80% chance of finding a rise this large, at the usual 5% error rate.")


def experiment_tab() -> None:
    st.markdown("Upload an A/B test, one row per customer, or explore the example.")
    file = st.file_uploader("CSV file", type="csv", key="upload")
    st.caption("Remove names, emails and other personal details before uploading.")
    df = load_sample() if file is None else read_upload(file)
    if df is not None:
        if file is None:
            st.info(
                "Example: a random 5,000 of the 64,000 customers in the Hillstrom email test. "
                "The full results are in the readout memo."
            )
        if chosen := choose_columns(df, is_sample=file is None):
            show_experiment(df, chosen)

    st.divider()
    plan_a_test()
    with st.expander("Why not check every day and stop at the first win?"):
        st.markdown(
            "**Simulation.** In 10,000 made-up tests with no real effect, checking daily and "
            "stopping at the first p < 0.05 declared a false winner far more often than 5%."
        )
        st.image(str(ROOT / "reports" / "figures" / "peeking.png"))


# ---------- Tab 2: plan a campaign ----------


def profit_chart(results: list[ProfitResult], budget: float) -> go.Figure:
    names = [
        STRATEGY_LABELS[r.strategy] + (" (over budget)" if r.spend > budget else "")
        for r in results
    ]
    profits = [r.profit_mean for r in results]
    fig = go.Figure(
        go.Scatter(
            x=profits,
            y=names,
            mode="markers+text",
            text=[rupees(p) for p in profits],
            textposition="top center",
            marker={"color": BLUE, "size": 12},
            error_x={
                "type": "data",
                "symmetric": False,
                "array": [r.profit_high - r.profit_mean for r in results],
                "arrayminus": [r.profit_mean - r.profit_low for r in results],
                "color": BLUE,
                "thickness": 2,
                "width": 6,
            },
            customdata=[[rupees(r.profit_low), rupees(r.profit_high)] for r in results],
            hovertemplate="%{y}<br>%{text}<br>95% range: %{customdata[0]} to %{customdata[1]}"
            "<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_color=MUTED, line_width=1, line_dash="dash")
    style_chart(fig, height=340)
    fig.update_xaxes(title="Profit (₹)", tickformat=",")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig


def gain_chart(bins: pd.DataFrame, contacted_share: float) -> go.Figure:
    curve = gain_curve(bins)
    fig = go.Figure()
    for strategy, color in (("uplift", BLUE), ("likely_buyers", ORANGE)):
        line = curve[curve["strategy"] == strategy]
        fig.add_scatter(
            x=line["share"],
            y=line["gain_per_1000"],
            name=STRATEGY_LABELS[strategy],
            line={"color": color, "width": 2},
            hovertemplate="%{y:.2f}",
        )
    total = curve.loc[curve["share"] == 1, "gain_per_1000"].iloc[0]
    fig.add_scatter(
        x=[0, 1],
        y=[0, total],
        name="Random customers",
        mode="lines",
        line={"color": MUTED, "width": 1.5, "dash": "dash"},
        hovertemplate="%{y:.2f}",
    )
    fig.add_vline(
        x=contacted_share,
        line_color=MUTED,
        line_width=1,
        annotation_text="your budget",
        annotation_font_color=MUTED,
    )
    style_chart(fig, height=380)
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(title="Share of customers contacted, best first", tickformat=".0%")
    fig.update_yaxes(title="Extra sales per 1,000 customers")
    return fig


def campaign_tab() -> None:
    st.markdown("With a limited budget, who should you contact?")
    name = st.selectbox("Campaign", list(CAMPAIGNS), key="campaign")
    left, middle, right = st.columns(3)
    budget = left.number_input("Budget (₹)", 1, None, 50_000, 5_000, key="budget")
    cost = middle.number_input("Cost per contact (₹)", 0.01, None, 10.0, 1.0, key="cost")
    margin = right.number_input("Profit per extra sale (₹)", 1, None, 2_500, 100, key="margin")
    st.caption("The starting cost and profit are assumptions. Replace them with your own.")

    try:
        results = campaign_results(name, budget, cost, margin)
    except ValueError as error:
        st.error(f"Please check your inputs: {error}.")
        return

    _, bins, audience = load_campaign(name)
    by_name = {r.strategy: r for r in results}
    st.subheader("Expected profit")
    st.plotly_chart(profit_chart(results, budget), width="stretch", config=NO_TOOLBAR)
    st.caption(
        "Dots are best estimates and lines are 95% ranges. When ranges overlap a lot, the data "
        'cannot tell the strategies apart. "Everyone" ignores the budget.'
    )
    st.dataframe(
        pd.DataFrame(
            {
                "Who is contacted": [STRATEGY_LABELS[r.strategy] for r in results],
                "Customers contacted": [r.n_targeted for r in results],
                "Spend": [rupees(r.spend) for r in results],
                "Extra sales": [round(r.incremental_conversions, 1) for r in results],
                "Profit": [rupees(r.profit_mean) for r in results],
                "95% range": [
                    f"{rupees(r.profit_low)} to {rupees(r.profit_high)}" for r in results
                ],
            }
        ),
        hide_index=True,
        width="stretch",
        column_config={"Customers contacted": st.column_config.NumberColumn(format="localized")},
    )

    st.subheader("How good is the ranking?")
    share = by_name["uplift"].n_targeted / audience
    st.plotly_chart(gain_chart(bins, share), width="stretch", config=NO_TOOLBAR)
    st.caption(
        "This is a Qini-style curve. The further a line rises above the dashed one, the better "
        "that ranking finds customers who buy because they were contacted."
    )
    if name == CRITEO:
        st.caption(
            f"Based on 4.2 million held-out Criteo users, scaled to an audience of {audience:,}. "
            "Criteo altered the data before publishing it, so read the comparison between "
            "strategies, not the exact sales."
        )
    else:
        st.caption(f"Based on {audience:,} held-out customers from the 2008 Hillstrom test.")


st.set_page_config(page_title="LiftLab", layout="wide")
st.title("LiftLab")
st.markdown("Read an A/B test correctly, then decide who should get the campaign.")
read_tab, plan_tab = st.tabs(["Read an experiment", "Plan a campaign"])
with read_tab:
    experiment_tab()
with plan_tab:
    campaign_tab()
