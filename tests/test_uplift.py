import numpy as np
import pandas as pd
import pytest
from causalml.metrics import qini_score

from liftlab.uplift import (
    bootstrap_qini,
    evaluate,
    fit_uplift,
    hillstrom_policy,
    policy_gain,
    predict_uplift,
    response_scores,
    stratified_split,
)


@pytest.fixture(scope="module")
def synthetic():
    """The email adds 0.2 to the conversion rate, but only for customers with f0 > 0.

    f1 marks frequent buyers, who buy with or without the email.
    """
    rng = np.random.default_rng(42)
    n = 20_000
    X = pd.DataFrame({"f0": rng.normal(size=n), "f1": rng.normal(size=n)})
    treated = rng.integers(0, 2, n)
    rate = 0.05 + 0.4 * (X["f1"] > 1) + 0.2 * treated * (X["f0"] > 0)
    y = (rng.random(n) < rate).astype(int).to_numpy()
    train, test = np.arange(n) < 14_000, np.arange(n) >= 14_000
    return X, treated, y, train, test


def labels(treated):
    return np.where(treated == 1, "email", "control")


@pytest.mark.parametrize("kind", ["t", "x"])
def test_learners_beat_random_and_response_on_synthetic(synthetic, kind):
    X, treated, y, train, test = synthetic
    model = fit_uplift(X[train], labels(treated[train]), y[train], kind)
    uplift = predict_uplift(model, X[test])
    buyers = train & (treated == 1)
    response = response_scores(X[buyers], y[buyers], X[test], seed=42)

    result = evaluate({"uplift": uplift[:, 0], "response": response}, treated[test], y[test])
    qini = result.set_index("model")["qini"]

    assert uplift.shape == (6000, 1)
    assert qini["uplift"] > qini["response"] > qini["random"]
    helped = X.loc[test, "f0"].to_numpy() > 0
    assert uplift[helped, 0].mean() == pytest.approx(0.2, abs=0.05)
    assert uplift[~helped, 0].mean() == pytest.approx(0.0, abs=0.05)


def test_two_emails_give_one_named_column_each(synthetic):
    X, _, _, _, _ = synthetic
    rng = np.random.default_rng(1)
    arm = rng.choice(["control", "mens", "womens"], len(X))
    gain = np.select([arm == "mens", arm == "womens"], [0.3, 0.1], 0)
    y = (rng.random(len(X)) < 0.1 + gain).astype(int)

    for kind in ("t", "x"):
        model = fit_uplift(X, arm, y, kind)
        assert model.treatments == ["mens", "womens"]
        means = predict_uplift(model, X).mean(axis=0)
        np.testing.assert_allclose(means, [0.3, 0.1], atol=0.03)


def test_fit_is_reproducible(synthetic):
    X, treated, y, _, _ = synthetic
    first, second = (
        predict_uplift(fit_uplift(X, labels(treated), y, "x", seed=3), X) for _ in range(2)
    )

    np.testing.assert_array_equal(first, second)


def test_fit_needs_control_arm(synthetic):
    X, _, y, _, _ = synthetic

    with pytest.raises(ValueError, match="control"):
        fit_uplift(X, np.full(len(X), "email"), y, "t")


def test_evaluate_top_k_uplift_by_hand():
    # Best 10% by score: one treated buyer, one control non-buyer, so uplift = 1 - 0.
    n = 20
    treated = np.tile([1, 0], n // 2)
    y = np.zeros(n, dtype=int)
    y[[0, 3]] = 1
    result = evaluate({"model": -np.arange(n)}, treated, y).set_index("model")

    assert list(result.columns) == ["qini", "auuc", "uplift_top10", "uplift_top20", "uplift_top30"]
    assert list(result.index) == ["model", "random"]
    assert result.loc["model", "uplift_top10"] == 1.0
    assert result.loc["model", "uplift_top20"] == 0.0
    assert result.loc["model", "uplift_top30"] == 0.0


def test_bootstrap_qini_centres_on_causalml_score(synthetic):
    X, treated, y, _, test = synthetic
    scores = {"good": X.loc[test, "f0"].to_numpy(), "bad": -X.loc[test, "f0"].to_numpy()}
    expected = qini_score(pd.DataFrame(scores | {"y": y[test], "w": treated[test]}))

    unweighted = bootstrap_qini(scores, treated[test], y[test], n_boot=0)
    draws = bootstrap_qini(scores, treated[test], y[test], n_boot=200)

    assert unweighted.loc[0, "good"] == pytest.approx(expected["good"], abs=1e-3)
    assert unweighted.loc[0, "bad"] == pytest.approx(expected["bad"], abs=1e-3)
    assert draws.shape == (200, 2)
    assert draws["good"].mean() == pytest.approx(expected["good"], abs=0.02)
    assert 0.005 < draws["good"].std() < 0.1


def test_policy_picks_highest_positive():
    uplift = np.array([[0.1, 0.2], [-0.1, -0.2], [0.3, 0.1]])

    policy = hillstrom_policy(uplift[:, 0], uplift[:, 1])

    assert policy.tolist() == ["womens", "none", "mens"]


def test_policy_gain_by_hand():
    # Half are sent the men's email (rate 1 vs 0), half nothing: gain = 0.5 per customer.
    policy = np.array(["mens"] * 4 + ["none"] * 4)
    arm = np.array(["mens", "mens", "control", "control"] * 2)
    y = np.array([1, 1, 0, 0, 1, 1, 0, 0])

    assert policy_gain(policy, arm, y) == pytest.approx(0.5)


def test_stratified_split_keeps_rates_and_every_row():
    strata = np.array(["a"] * 900 + ["b"] * 100)

    train, test = stratified_split(strata, test_share=0.3, seed=42)

    assert sorted([*train, *test]) == list(range(1000))
    assert (len(test), (strata[test] == "b").sum()) == (300, 30)
    # Shuffled, so tied scores are not ordered by arm or outcome.
    assert (np.diff(test) < 0).any()
