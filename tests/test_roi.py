import numpy as np
import pandas as pd
import pytest

from liftlab.roi import (
    campaign_bins,
    campaign_profit,
    compare_binned_strategies,
    compare_strategies,
    email_campaign,
    gain_curve,
    profit_draws,
    score_bins,
)

SCORES = np.array([4, 3, 2, 1])
TREATED = np.array([1, 0, 1, 0])
Y = np.array([1, 0, 0, 0])


def hand_example(**changes):
    settings = {"budget": 20, "cost_per_contact": 10, "margin": 100, "strategy": "uplift"}
    return campaign_profit(SCORES, TREATED, Y, **(settings | changes))


@pytest.fixture
def campaign():
    """The email only works on the first half, which the uplift score ranks first."""
    rng = np.random.default_rng(42)
    n = 10_000
    treated, persuadable = rng.integers(0, 2, n), np.arange(n) < n // 2
    df = pd.DataFrame(
        {
            "treated": treated,
            "conversion": (rng.random(n) < 0.1 + 0.2 * treated * persuadable).astype(int),
            "uplift": persuadable + rng.random(n) / 10,
            "likely_buyers": rng.random(n),
        }
    )
    return df.sample(frac=1, random_state=42, ignore_index=True)


def test_profit_hand_example():
    result = hand_example()

    assert result.strategy == "uplift"
    assert result.n_targeted == 2
    assert result.spend == 20
    assert result.incremental_conversions == pytest.approx(2.0)
    assert result.profit_mean == pytest.approx(180)


def test_leftover_budget_is_not_spent():
    result = hand_example(budget=29)

    assert (result.n_targeted, result.spend) == (2, 20)


def test_budget_division_ignores_float_rounding():
    # 0.3 / 0.1 is 2.9999999999999996 in floating point, but it buys 3 contacts.
    assert hand_example(budget=0.3, cost_per_contact=0.1).n_targeted == 3


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"cost_per_contact": 0}, "cost_per_contact"),
        ({"cost_per_contact": -1}, "cost_per_contact"),
        ({"margin": 0}, "margin"),
        ({"margin": float("nan")}, "margin"),
        ({"budget": 9}, "budget"),
        ({"budget": 10}, "too few"),
        ({"strategy": "guess"}, "strategy"),
    ],
)
def test_invalid_inputs_raise(changes, message):
    with pytest.raises(ValueError, match=message):
        hand_example(**changes)


def test_everyone_ignores_budget():
    result = hand_example(strategy="everyone")

    assert result.n_targeted == len(Y)
    assert result.spend == 40


def test_random_uses_average_effect_not_one_lucky_draw():
    # Overall effect 1/2 - 0/2 = 0.5, so two random contacts bring 1 extra conversion.
    assert hand_example(strategy="random").incremental_conversions == pytest.approx(1.0)


def test_compare_strategies_finds_persuadable_customers(campaign):
    results = compare_strategies(campaign, budget=4000, cost_per_contact=1, margin=10)
    by_name = {result.strategy: result for result in results}

    assert list(by_name) == ["uplift", "likely_buyers", "everyone", "random"]
    assert by_name["uplift"].incremental_conversions == pytest.approx(800, rel=0.15)
    assert by_name["random"].incremental_conversions == pytest.approx(400, rel=0.2)
    assert by_name["uplift"].profit_mean > by_name["likely_buyers"].profit_mean
    for result in results:
        assert result.profit_low < result.profit_mean < result.profit_high


def test_profit_draws_are_paired_and_seeded(campaign):
    args = (campaign["treated"], campaign["conversion"], 4000, 1, 10)

    first = profit_draws(campaign["uplift"], *args, "uplift", n_boot=50)

    np.testing.assert_array_equal(
        first, profit_draws(campaign["uplift"], *args, "uplift", n_boot=50)
    )
    # Contacting all customers gives the same draws whatever the ranking: same resamples.
    np.testing.assert_allclose(
        profit_draws(campaign["uplift"], *args, "everyone", n_boot=50),
        profit_draws(campaign["likely_buyers"], *args, "everyone", n_boot=50),
    )


def test_email_campaign_keeps_one_email_and_control():
    saved = pd.DataFrame(
        {
            "arm": ["mens", "womens", "control"],
            "conversion": [1, 1, 0],
            "conversion_x_mens": [0.3, 0.2, 0.1],
            "conversion_response_mens": [0.6, 0.5, 0.4],
        }
    )

    result = email_campaign(saved, "mens")

    assert result.to_dict("list") == {
        "treated": [1, 0],
        "conversion": [1, 0],
        "uplift": [0.3, 0.1],
        "likely_buyers": [0.6, 0.4],
    }


def test_score_bins_count_every_customer_best_first():
    bins = score_bins(SCORES, TREATED, Y, n_bins=2)

    assert bins.to_dict("list") == {
        "bin": [0, 1],
        "treated": [1, 1],
        "control": [1, 1],
        "treated_conversions": [1, 0],
        "control_conversions": [0, 0],
    }


def test_binned_strategies_match_row_level_results(campaign):
    """An audience the size of the test set must give the same answer as the raw rows."""
    bins = campaign_bins(campaign, n_bins=1000)
    binned = compare_binned_strategies(bins, len(campaign), 4000, 1, 10)
    rows = compare_strategies(campaign, 4000, 1, 10, n_boot=1000)

    for from_bins, from_rows in zip(binned, rows, strict=True):
        assert from_bins.strategy == from_rows.strategy
        assert from_bins.n_targeted == from_rows.n_targeted
        assert from_bins.profit_mean == pytest.approx(from_rows.profit_mean)
        width = from_rows.profit_high - from_rows.profit_low
        assert from_bins.profit_low == pytest.approx(from_rows.profit_low, abs=0.2 * width)
        assert from_bins.profit_high == pytest.approx(from_rows.profit_high, abs=0.2 * width)


def test_binned_strategies_scale_to_another_audience(campaign):
    bins = campaign_bins(campaign, n_bins=1000)

    small = compare_binned_strategies(bins, 10_000, 4000, 1, 10)
    large = compare_binned_strategies(bins, 100_000, 40_000, 1, 10)

    for a, b in zip(small, large, strict=True):
        assert b.profit_mean == pytest.approx(10 * a.profit_mean)


def test_binned_strategies_split_a_bin_when_budget_ends_inside_it(campaign):
    bins = campaign_bins(campaign, n_bins=10)

    uplift = compare_binned_strategies(bins, 10_000, 500, 1, 10)[0]

    first = bins[(bins["strategy"] == "uplift") & (bins["bin"] == 0)].iloc[0]
    effect = first["treated_conversions"] / first["treated"]
    effect -= first["control_conversions"] / first["control"]
    assert uplift.incremental_conversions == pytest.approx(500 * effect)


def test_binned_strategies_reject_bad_budget(campaign):
    with pytest.raises(ValueError, match="budget"):
        compare_binned_strategies(campaign_bins(campaign), 10_000, 1, 10, 100)


def test_gain_curve_ends_at_overall_effect(campaign):
    curve = gain_curve(campaign_bins(campaign, n_bins=100))
    rates = campaign.groupby("treated")["conversion"].mean()

    ends = curve[curve["share"] == 1].set_index("strategy")["gain_per_1000"]
    starts = curve[curve["share"] == 0]["gain_per_1000"]
    assert set(ends.index) == {"uplift", "likely_buyers"}
    np.testing.assert_allclose(ends, 1000 * (rates[1] - rates[0]))
    assert (starts == 0).all()
