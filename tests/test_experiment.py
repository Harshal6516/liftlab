import numpy as np
import pytest

from liftlab.experiment import (
    Effect,
    SRMResult,
    bootstrap_ci,
    proportion_effect,
    recommend,
    srm_check,
    welch_effect,
)


def binary(successes: int, n: int) -> np.ndarray:
    return np.r_[np.ones(successes), np.zeros(n - successes)]


def test_srm_balanced_passes():
    result = srm_check([5000, 5000], [0.5, 0.5])

    assert result.passed is True
    assert result.p_value == pytest.approx(1.0)


def test_srm_imbalanced_fails():
    result = srm_check([5000, 5500], [0.5, 0.5])

    assert result.statistic == pytest.approx(23.81, rel=1e-3)
    assert result.passed is False


def test_srm_respects_planned_ratio():
    # 85/15 is healthy when 85/15 was the plan, as in Criteo.
    assert srm_check([8500, 1500], [0.85, 0.15]).passed is True
    assert srm_check([8500, 1500], [0.5, 0.5]).passed is False


def test_proportion_effect_known_values():
    effect = proportion_effect(binary(60, 100), binary(50, 100))

    assert effect.estimate == pytest.approx(0.10)
    assert effect.ci_low == pytest.approx(-0.0372, abs=1e-3)
    assert effect.ci_high == pytest.approx(0.2372, abs=1e-3)
    assert effect.p_value == pytest.approx(0.1531, abs=1e-3)


def test_proportion_effect_zero_conversions_is_finite():
    effect = proportion_effect(np.zeros(100), np.zeros(100))

    assert effect.estimate == 0
    assert np.isfinite([effect.ci_low, effect.ci_high, effect.p_value]).all()
    # Seeing no conversions in 100 people does not prove the rates are identical.
    assert effect.ci_low < 0 < effect.ci_high


def test_one_customer_per_arm_is_not_a_winner():
    effect = proportion_effect(np.array([1]), np.array([0]))

    assert effect.ci_low < 0 < effect.ci_high


def test_welch_effect_known_values():
    # Means 5 and 3, both variances 2.5, n = 5: se = 1, df = 8, t(0.975, 8) = 2.306.
    effect = welch_effect(np.array([3, 4, 5, 6, 7]), np.array([1, 2, 3, 4, 5]))

    assert effect.estimate == pytest.approx(2.0)
    assert effect.ci_low == pytest.approx(2.0 - 2.306, abs=1e-3)
    assert effect.ci_high == pytest.approx(2.0 + 2.306, abs=1e-3)
    assert effect.p_value == pytest.approx(0.0805, abs=1e-3)


def test_welch_effect_no_spend_is_finite():
    effect = welch_effect(np.zeros(50), np.zeros(50))

    assert effect == Effect(0.0, 0.0, 0.0, 1.0)


@pytest.mark.parametrize("function", [proportion_effect, welch_effect, bootstrap_ci])
def test_empty_arm_raises(function):
    with pytest.raises(ValueError, match="each arm"):
        function(np.array([]), np.array([1.0, 0.0]))


def test_bootstrap_ci_contains_true_diff():
    rng = np.random.default_rng(42)
    treated, control = rng.exponential(2.0, 5000), rng.exponential(1.0, 5000)

    low, high = bootstrap_ci(treated, control)

    assert low < 1.0 < high
    assert high - low < 0.2


def test_bootstrap_ci_is_reproducible():
    values = np.random.default_rng(1).exponential(1.0, 500)

    assert bootstrap_ci(values, values, seed=7) == bootstrap_ci(values, values, seed=7)
    assert bootstrap_ci(values, values, seed=7) != bootstrap_ci(values, values, seed=8)


HEALTHY = SRMResult(0.0, 1.0, True)
BROKEN = SRMResult(50.0, 0.0, False)
POSITIVE = Effect(0.02, 0.01, 0.03, 0.001)


@pytest.mark.parametrize(
    ("srm", "effect", "expected"),
    [
        (BROKEN, POSITIVE, "Stop: randomisation is broken (SRM failed)."),
        (HEALTHY, POSITIVE, "Ship: the effect is positive and its 95% CI excludes zero."),
        (
            HEALTHY,
            Effect(-0.02, -0.03, -0.01, 0.001),
            "Don't ship: the effect is negative and its 95% CI excludes zero.",
        ),
        (HEALTHY, Effect(0.01, -0.01, 0.03, 0.3), "Keep running: the 95% CI includes zero."),
        (HEALTHY, Effect(0.01, 0.0, 0.02, 0.05), "Keep running: the 95% CI includes zero."),
    ],
)
def test_recommend_branches(srm, effect, expected):
    assert recommend(srm, effect) == expected
