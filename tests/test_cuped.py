import numpy as np
import pytest

from liftlab.experiment import cuped, welch_effect


@pytest.fixture
def experiment():
    """Outcome driven mostly by past behaviour x, plus a true effect of 0.5."""
    rng = np.random.default_rng(42)
    n = 20_000
    x = rng.normal(size=n)
    treat = rng.random(n) < 0.5
    y = 2 * x + rng.normal(size=n) + 0.5 * treat
    return y, x, treat


def test_cuped_reduces_variance(experiment):
    y, x, treat = experiment
    plain = welch_effect(y[treat], y[~treat])

    result = cuped(y, x, treat)

    assert 0.75 <= result.variance_reduction <= 0.85
    assert result.theta == pytest.approx(2.0, abs=0.05)
    assert result.effect.estimate == pytest.approx(0.5, abs=0.05)
    assert result.effect.ci_high - result.effect.ci_low < 0.6 * (plain.ci_high - plain.ci_low)
    assert result.note == ""


def test_cuped_accepts_zero_one_treatment(experiment):
    y, x, treat = experiment

    assert cuped(y, x, treat.astype(int)) == cuped(y, x, treat)


def test_unrelated_covariate_changes_almost_nothing(experiment):
    y, _, treat = experiment
    noise = np.random.default_rng(7).normal(size=len(y))

    result = cuped(y, noise, treat)

    assert 0 <= result.variance_reduction < 0.001
    assert result.effect.estimate == pytest.approx(
        welch_effect(y[treat], y[~treat]).estimate, abs=0.005
    )


@pytest.mark.parametrize("bad_value", ["constant", "missing"])
def test_cuped_unusable_covariate_falls_back(experiment, bad_value):
    y, x, treat = experiment
    x = np.full_like(x, 0.1) if bad_value == "constant" else np.r_[np.nan, x[1:]]

    result = cuped(y, x, treat)

    assert result.variance_reduction == 0.0
    assert result.theta == 0.0
    assert bad_value in result.note
    assert result.effect == welch_effect(y[treat], y[~treat])


def test_cuped_constant_outcome_is_finite(experiment):
    _, x, treat = experiment

    result = cuped(np.zeros(len(x)), x, treat)

    assert result.variance_reduction == 0.0
    assert result.effect.estimate == 0.0


def test_cuped_rejects_mismatched_lengths():
    with pytest.raises(ValueError, match="same length"):
        cuped(np.zeros(3), np.zeros(4), np.array([True, False, True]))
