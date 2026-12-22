import numpy as np
import pandas as pd
import pytest

from liftlab.roi import campaign_profit, compare_strategies, email_campaign, profit_draws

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
