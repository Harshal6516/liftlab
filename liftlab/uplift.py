"""Who should get the campaign? Uplift models, their evaluation, and the email policy."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd
from causalml.inference.meta import BaseTClassifier, BaseXClassifier
from causalml.metrics import auuc_score, qini_score
from lightgbm import LGBMClassifier, LGBMRegressor

CONTROL = "control"
# Small, slow-learning trees, because conversions are rare. Fixed in advance and never tuned
# on the test data.
LGBM_SETTINGS = {
    "n_estimators": 200,
    "learning_rate": 0.05,
    "num_leaves": 15,
    "min_child_samples": 200,
    "deterministic": True,
    "force_row_wise": True,
    "verbose": -1,
}


@dataclass(frozen=True)
class UpliftModel:
    learner: BaseTClassifier | BaseXClassifier
    treatments: list[str]
    propensity: dict[str, float]  # share treated, among that arm and control


def stratified_split(
    strata: np.ndarray, test_share: float = 0.3, seed: int = 42
) -> tuple[np.ndarray, np.ndarray]:
    """Shuffled train and test row numbers, with every stratum split in the same proportion."""
    order = np.random.default_rng(seed).permutation(len(strata))
    groups = pd.Series(np.asarray(strata)[order])
    position = groups.groupby(groups).cumcount().to_numpy()
    size = groups.map(groups.value_counts()).to_numpy()
    in_test = position < np.round(size * test_share)
    return order[~in_test], order[in_test]


def _features(X: pd.DataFrame | np.ndarray) -> np.ndarray:
    return np.asarray(X, dtype=np.float32)


def fit_uplift(
    X: pd.DataFrame | np.ndarray,
    treatment: np.ndarray,
    y: np.ndarray,
    kind: Literal["t", "x"],
    seed: int = 42,
) -> UpliftModel:
    """Learn how much each treatment changes the chance of y=1, per customer."""
    treatment = np.asarray(treatment)
    counts = {str(arm): int((treatment == arm).sum()) for arm in np.unique(treatment)}
    if CONTROL not in counts or len(counts) < 2:
        raise ValueError("treatment needs a 'control' arm and at least one other arm")
    treatments = sorted(set(counts) - {CONTROL})
    # Customers were randomised, so the chance of treatment is a known constant.
    propensity = {arm: counts[arm] / (counts[arm] + counts[CONTROL]) for arm in treatments}

    settings = LGBM_SETTINGS | {"random_state": seed}
    data = {"X": _features(X), "treatment": treatment, "y": np.asarray(y)}
    if kind == "t":
        learner = BaseTClassifier(learner=LGBMClassifier(**settings), control_name=CONTROL)
    elif kind == "x":
        learner = BaseXClassifier(
            outcome_learner=LGBMClassifier(**settings),
            effect_learner=LGBMRegressor(**settings),
            control_name=CONTROL,
        )
        data["p"] = _constant_propensity(propensity, len(treatment))
    else:
        raise ValueError("kind must be 't' or 'x'")
    learner.fit(**data)
    return UpliftModel(learner, treatments, propensity)


def _constant_propensity(propensity: dict[str, float], n: int) -> dict[str, np.ndarray]:
    return {arm: np.full(n, share) for arm, share in propensity.items()}


def predict_uplift(model: UpliftModel, X: pd.DataFrame | np.ndarray) -> np.ndarray:
    """Predicted uplift, one column per treatment in the order of model.treatments."""
    X = _features(X)
    if isinstance(model.learner, BaseXClassifier):
        return model.learner.predict(X=X, p=_constant_propensity(model.propensity, len(X)))
    return model.learner.predict(X=X)


def response_scores(
    X_train: pd.DataFrame | np.ndarray,
    y_train_treated_only: np.ndarray,
    X_test: pd.DataFrame | np.ndarray,
    seed: int = 42,
) -> np.ndarray:
    """The usual "likely buyer" model: chance of y=1, learned from treated customers only."""
    model = LGBMClassifier(**LGBM_SETTINGS, random_state=seed)
    model.fit(_features(X_train), np.asarray(y_train_treated_only))
    return model.predict_proba(_features(X_test))[:, 1]


def _top_uplift(score: np.ndarray, treated: np.ndarray, y: np.ndarray, share: float) -> float:
    top = np.argsort(-score, kind="stable")[: int(round(len(score) * share))]
    treated, y = treated[top] == 1, y[top]
    if treated.all() or not treated.any():
        return np.nan
    return float(y[treated].mean() - y[~treated].mean())


def with_random(scores: dict[str, np.ndarray], n: int, seed: int = 42) -> dict[str, np.ndarray]:
    return scores | {"random": np.random.default_rng(seed).random(n)}


def evaluate(scores: dict[str, np.ndarray], treatment01: np.ndarray, y: np.ndarray) -> pd.DataFrame:
    """Score each ranking on held-out customers. A random ranking is always added.

    Qini and AUUC are normalised by the overall effect: random targeting scores about 0 on
    Qini and about 0.5 on AUUC.
    """
    treated, y = np.asarray(treatment01), np.asarray(y)
    scores = with_random(scores, len(y))
    frame = pd.DataFrame(scores | {"y": y, "w": treated})
    qini = qini_score(frame, outcome_col="y", treatment_col="w", normalize=True)
    auuc = auuc_score(frame, outcome_col="y", treatment_col="w", normalize=True)
    return pd.DataFrame(
        [
            {
                "model": name,
                "qini": qini[name],
                "auuc": auuc[name],
                "uplift_top10": _top_uplift(score, treated, y, 0.1),
                "uplift_top20": _top_uplift(score, treated, y, 0.2),
                "uplift_top30": _top_uplift(score, treated, y, 0.3),
            }
            for name, score in scores.items()
        ]
    )


def bootstrap_qini(
    scores: dict[str, np.ndarray],
    treatment01: np.ndarray,
    y: np.ndarray,
    n_boot: int = 200,
    seed: int = 42,
) -> pd.DataFrame:
    """Normalised Qini on resampled customers: one row per resample, one column per model.

    Every model sees the same resample, so columns can be subtracted to compare two models.
    Resampling uses random (Poisson) weights, which avoids sorting again each time. With
    n_boot=0 the result is one row for the original data.
    """
    treated, y = np.asarray(treatment01) == 1, np.asarray(y, dtype=np.float32)
    orders = {name: np.argsort(-np.asarray(score), kind="stable") for name, score in scores.items()}
    rng = np.random.default_rng(seed)

    rows = []
    for _ in range(max(n_boot, 1)):
        weight = rng.poisson(1.0, len(y)).astype(np.uint8) if n_boot else np.ones(len(y), np.uint8)
        rows.append(
            {
                name: _weighted_qini(weight[order], treated[order], y[order])
                for name, order in orders.items()
            }
        )
    return pd.DataFrame(rows)


def _weighted_qini(weight: np.ndarray, treated: np.ndarray, y: np.ndarray) -> float:
    in_treated, in_control = weight * treated, weight * ~treated
    n_t, n_c = in_treated.cumsum(dtype=float), in_control.cumsum(dtype=float)
    gained = (in_treated * y).cumsum(dtype=float)
    baseline = (in_control * y).cumsum(dtype=float)
    # Extra conversions among the treated so far, against a control group scaled to that size.
    curve = gained - np.divide(baseline * n_t, n_c, out=np.zeros_like(n_c), where=n_c > 0)
    share = (n_t + n_c) / (n_t[-1] + n_c[-1])
    return float(np.average(curve / abs(curve[-1]) - np.sign(curve[-1]) * share, weights=weight))


def hillstrom_policy(uplift_mens: np.ndarray, uplift_womens: np.ndarray) -> np.ndarray:
    """Choose the email with the highest predicted uplift, or none if neither helps."""
    uplift_mens, uplift_womens = np.asarray(uplift_mens), np.asarray(uplift_womens)
    best = np.where(uplift_mens >= uplift_womens, "mens", "womens")
    return np.where(np.maximum(uplift_mens, uplift_womens) > 0, best, "none")


def policy_gain(policy: np.ndarray, arm: np.ndarray, y: np.ndarray) -> float:
    """Extra y per customer from following the policy instead of sending nothing.

    Works because arms were random: among customers the policy would send an email to, those
    who happened to get that email are compared with those who happened to get none.
    """
    gain = 0.0
    for choice in np.unique(policy):
        if choice == "none":
            continue
        chosen = policy == choice
        treated, control = y[chosen & (arm == choice)], y[chosen & (arm == CONTROL)]
        if len(treated) and len(control):
            gain += chosen.mean() * (treated.mean() - control.mean())
    return float(gain)
