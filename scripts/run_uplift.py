"""Train and score uplift models. Writes to RESULTS.md.

Usage:
    python scripts/run_uplift.py --dataset hillstrom
    python scripts/run_uplift.py --dataset criteo --sample 1000000
    python scripts/run_uplift.py --dataset criteo --full
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from liftlab.criteo import FEATURES, OUTCOMES, load_criteo
from liftlab.experiment import srm_check
from liftlab.formatting import markdown_table, points
from liftlab.metrics import connect
from liftlab.results import write_section
from liftlab.roi import campaign_bins
from liftlab.uplift import (
    bootstrap_qini,
    evaluate,
    fit_uplift,
    hillstrom_policy,
    policy_gain,
    predict_uplift,
    response_scores,
    stratified_split,
    with_random,
)

ROOT = Path(__file__).parent.parent
RAW = ROOT / "data" / "raw"
COMMAND = "uv run python scripts/run_uplift.py"
EMAILS = {"mens": "Men's email", "womens": "Women's email"}
MODEL_LABELS = {
    "t": "T-learner",
    "x": "X-learner",
    "response": "Likely buyers",
    "random": "Random",
}
HEADER = [
    "Outcome",
    "Model",
    "Qini (95% CI)",
    "Qini minus likely buyers (95% CI)",
    "AUUC",
    "Uplift in top 10%",
    "Top 20%",
    "Top 30%",
]
HOW_TO_READ = (
    "Models were trained on 70% of customers and scored on the other 30%. Qini is normalised: "
    "0 is no better than random, higher is better. Intervals come from resampling the test "
    "customers, so they leave out the luck of the training split. A difference counts as real "
    "only if its interval excludes zero."
)


def interval(draws: pd.Series) -> str:
    low, high = draws.quantile([0.025, 0.975])
    return f"({low:+.3f} to {high:+.3f})"


def score_rows(
    label: str, scores: dict[str, np.ndarray], treated: np.ndarray, y: np.ndarray, n_boot: int
) -> list[list[str]]:
    """One formatted table row per model, including the comparison with likely buyers."""
    result = evaluate(scores, treated, y).set_index("model")
    draws = bootstrap_qini(with_random(scores, len(y)), treated, y, n_boot)
    rows = []
    for name, row in result.iterrows():
        versus = "–"
        if name != "response":
            gap = row["qini"] - result.loc["response", "qini"]
            versus = f"{gap:+.3f} {interval(draws[name] - draws['response'])}"
        rows.append(
            [
                label,
                MODEL_LABELS[name],
                f"{row['qini']:+.3f} {interval(draws[name])}",
                versus,
                f"{row['auuc']:.3f}",
                points(row["uplift_top10"]),
                points(row["uplift_top20"]),
                points(row["uplift_top30"]),
            ]
        )
    return rows


def run_hillstrom() -> None:
    command = f"{COMMAND} --dataset hillstrom"
    with connect(RAW / "hillstrom.csv") as con:
        df = con.sql("SELECT * FROM hillstrom").df()
    features = pd.get_dummies(
        df[["recency", "history", "mens", "womens", "newbie", "zip_code", "channel"]],
        columns=["zip_code", "channel"],
    )
    strata = df["arm"] + df["visit"].astype(str) + df["conversion"].astype(str)
    train, test = stratified_split(strata.to_numpy())
    X_train, X_test = features.iloc[train], features.iloc[test]
    arm_train, arm_test = df["arm"].to_numpy()[train], df["arm"].to_numpy()[test]

    saved = df.iloc[test][["arm", "visit", "conversion", "spend"]].reset_index(drop=True)
    rows = []
    for outcome in ("visit", "conversion"):
        y_train, y_test = df[outcome].to_numpy()[train], df[outcome].to_numpy()[test]
        for kind in ("t", "x"):
            model = fit_uplift(X_train, arm_train, y_train, kind)
            predicted = predict_uplift(model, X_test)
            for i, arm in enumerate(model.treatments):
                saved[f"{outcome}_{kind}_{arm}"] = predicted[:, i]
        for arm, label in EMAILS.items():
            got_email = arm_train == arm
            saved[f"{outcome}_response_{arm}"] = response_scores(
                X_train[got_email], y_train[got_email], X_test
            )
            pair = np.isin(arm_test, [arm, "control"])
            scores = {
                kind: saved[f"{outcome}_{kind}_{arm}"].to_numpy()[pair]
                for kind in ("t", "x", "response")
            }
            treated = (arm_test[pair] == arm).astype(int)
            rows += score_rows(f"{label}: {outcome}", scores, treated, y_test[pair], n_boot=1000)
    write_section(
        "uplift_hillstrom",
        f"{HOW_TO_READ}\n\nTest customers: {len(test):,}, of whom "
        f"{int(saved['conversion'].sum())} bought something.\n\n" + markdown_table(HEADER, rows),
        command,
        ROOT / "RESULTS.md",
    )

    # Which single email is better is decided on training data, like the policy itself.
    train_rates = df.iloc[train].groupby("arm")["conversion"].mean()
    better = max(EMAILS, key=lambda arm: train_rates[arm])
    everyone = np.full(len(test), better)
    policies = {f"Send everyone the {EMAILS[better].lower()}": everyone}
    for kind in ("t", "x"):
        policy = hillstrom_policy(
            saved[f"conversion_{kind}_mens"], saved[f"conversion_{kind}_womens"]
        )
        policies[f"{MODEL_LABELS[kind]} picks per customer"] = policy
        saved[f"policy_{kind}"] = policy

    y, rng = saved["conversion"].to_numpy(), np.random.default_rng(42)
    resamples = [rng.integers(0, len(test), len(test)) for _ in range(1000)]
    draws = {
        name: np.array([policy_gain(policy[i], arm_test[i], y[i]) for i in resamples])
        for name, policy in policies.items()
    }
    baseline_name = next(iter(policies))
    policy_rows = []
    for name, policy in policies.items():
        gain = policy_gain(policy, arm_test, y)
        shares = ", ".join(f"{np.mean(policy == a):.0%} {a}" for a in ("mens", "womens", "none"))
        low, high = 1000 * np.quantile(draws[name], [0.025, 0.975])
        versus = "–"
        if name != baseline_name:
            gap = 1000 * (gain - policy_gain(everyone, arm_test, y))
            gap_low, gap_high = 1000 * np.quantile(
                draws[name] - draws[baseline_name], [0.025, 0.975]
            )
            versus = f"{gap:+.1f} ({gap_low:+.1f} to {gap_high:+.1f})"
        policy_rows.append(
            [name, shares, f"{1000 * gain:+.1f} ({low:+.1f} to {high:+.1f})", versus]
        )
    write_section(
        "hillstrom_policy",
        "Extra purchases per 1,000 customers, compared with sending no email, estimated on the "
        f"{len(test):,} test customers. Each policy uses predicted uplift in conversion and sends "
        "nothing when neither email is predicted to help.\n\n"
        + markdown_table(
            ["Policy", "Who gets what", "Extra purchases (95% CI)", "Versus one email for all"],
            policy_rows,
        ),
        command,
        ROOT / "RESULTS.md",
    )

    artifact = ROOT / "artifacts" / "hillstrom_test_scores.parquet"
    artifact.parent.mkdir(exist_ok=True)
    saved.to_parquet(artifact, index=False)


def run_criteo(sample_n: int | None) -> None:
    flag = f"--sample {sample_n}" if sample_n else "--full"
    df = load_criteo(RAW / "criteo.csv.gz", sample_n=sample_n)
    X, treated = df.select(FEATURES).to_numpy(), df["treatment"].to_numpy()
    outcomes = {name: df[name].to_numpy() for name in OUTCOMES}
    del df
    counts = [int((treated == 1).sum()), int((treated == 0).sum())]
    if sample_n:
        split = "Sampling keeps the original split, so the split is checked on the full data."
    else:
        srm = srm_check(counts, [0.85, 0.15])
        verdict = "passed" if srm.passed else "FAILED"
        split = f"Split check against 85/15: p = {srm.p_value:.3g} ({verdict})."

    strata = treated * 4 + outcomes["visit"] * 2 + outcomes["conversion"]
    train, test = stratified_split(strata)
    X_train, X_test = X[train], X[test]
    del X
    arm_train = np.where(treated[train] == 1, "ad", "control")
    got_ad = treated[train] == 1

    rows = []
    for outcome, y in outcomes.items():
        scores = {
            kind: predict_uplift(fit_uplift(X_train, arm_train, y[train], kind), X_test)[:, 0]
            for kind in ("t", "x")
        }
        scores["response"] = response_scores(X_train[got_ad], y[train][got_ad], X_test)
        rows += score_rows(outcome, scores, treated[test], y[test], n_boot=200)
        if outcome == "conversion" and not sample_n:
            # A small summary for the app, which never touches the raw data.
            campaign = pd.DataFrame(
                {
                    "treated": treated[test],
                    "conversion": y[test],
                    "uplift": scores["x"],
                    "likely_buyers": scores["response"],
                }
            )
            campaign_bins(campaign).to_parquet(
                ROOT / "artifacts" / "criteo_test_bins.parquet", index=False
            )
        print(f"{outcome} done", flush=True)

    write_section(
        "uplift_criteo_sample" if sample_n else "uplift_criteo_full",
        f"{len(treated):,} users: {counts[0]:,} shown ads, {counts[1]:,} not. "
        f"{split}\n\n"
        f"{HOW_TO_READ}\n\nTest users: {len(test):,}, of whom "
        f"{int(outcomes['conversion'][test].sum()):,} converted.\n\n"
        + markdown_table(HEADER, rows),
        f"{COMMAND} --dataset criteo {flag}",
        ROOT / "RESULTS.md",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=["hillstrom", "criteo"], required=True)
    size = parser.add_mutually_exclusive_group()
    size.add_argument("--sample", type=int, help="Criteo: use a stratified sample of this size")
    size.add_argument("--full", action="store_true", help="Criteo: use all rows")
    args = parser.parse_args()
    if args.dataset == "hillstrom":
        run_hillstrom()
    elif args.sample or args.full:
        run_criteo(args.sample)
    else:
        parser.error("criteo needs --sample N or --full")
    print("RESULTS.md updated")
