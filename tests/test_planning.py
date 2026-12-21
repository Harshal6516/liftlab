import numpy as np
import pytest

from liftlab.experiment import proportion_effect
from liftlab.planning import (
    days_needed,
    mde_proportions,
    sample_size_means,
    sample_size_proportions,
    sample_size_with_cuped,
)


def test_sample_size_proportions_known_value():
    assert sample_size_proportions(0.10, 0.01) == pytest.approx(14751, abs=1)


def test_sample_size_means_known_value():
    assert sample_size_means(sd=10, mde_abs=1) == 1570


def test_planned_sample_size_delivers_promised_power():
    """Simulate tests of the planned size with a real effect: about 80% should find it."""
    n = sample_size_proportions(0.10, 0.03)
    rng = np.random.default_rng(42)

    found = [
        proportion_effect(rng.random(n) < 0.13, rng.random(n) < 0.10).p_value < 0.05
        for _ in range(4000)
    ]

    assert np.mean(found) == pytest.approx(0.80, abs=0.03)


def test_mde_inverts_sample_size():
    assert mde_proportions(0.10, 14751) == pytest.approx(0.01, abs=1e-4)


def test_mde_impossible_with_too_few_customers():
    with pytest.raises(ValueError, match="too small"):
        mde_proportions(0.10, 2)


@pytest.mark.parametrize(("baseline", "mde"), [(0, 0.01), (1.2, 0.01), (0.1, 0), (0.95, 0.10)])
def test_sample_size_proportions_rejects_impossible_inputs(baseline, mde):
    with pytest.raises(ValueError):
        sample_size_proportions(baseline, mde)


@pytest.mark.parametrize(("sd", "mde"), [(0, 1), (-1, 1), (10, 0)])
def test_sample_size_means_rejects_impossible_inputs(sd, mde):
    with pytest.raises(ValueError):
        sample_size_means(sd, mde)


def test_cuped_shrinks_sample_size():
    assert sample_size_with_cuped(10000, 0.3) == 7000


@pytest.mark.parametrize("reduction", [-0.1, 1.0])
def test_cuped_rejects_impossible_reduction(reduction):
    with pytest.raises(ValueError):
        sample_size_with_cuped(10000, reduction)


def test_days_needed():
    assert days_needed(14751, 2, 5000) == 6


def test_days_needed_rejects_no_traffic():
    with pytest.raises(ValueError, match="daily_traffic"):
        days_needed(14751, 2, 0)
