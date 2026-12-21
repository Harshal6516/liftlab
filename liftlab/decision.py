"""Ship decision: the primary metric must win and no guardrail may get clearly worse."""

from dataclasses import dataclass
from typing import Literal

from liftlab.experiment import Effect, SRMResult, recommend


@dataclass(frozen=True)
class MetricSpec:
    name: str
    role: Literal["primary", "guardrail"]
    good_direction: Literal["increase", "decrease"]


@dataclass(frozen=True)
class Decision:
    verdict: str
    reasons: list[str]


# Every metric is per customer randomised. Per-buyer metrics are never guardrails: the email
# changes who buys, so buyers in the two arms are not comparable.
HILLSTROM_METRICS = (
    MetricSpec("conversion", "primary", "increase"),
    MetricSpec("spend", "guardrail", "increase"),
    MetricSpec("visit", "guardrail", "increase"),
)


def _change(effect: Effect, good_direction: str) -> str:
    if effect.ci_low > 0:
        return "better" if good_direction == "increase" else "worse"
    if effect.ci_high < 0:
        return "worse" if good_direction == "increase" else "better"
    return "no clear change"


def _reason(label: str, effect: Effect, change: str) -> str:
    interval = f"95% CI {effect.ci_low:+.4g} to {effect.ci_high:+.4g}"
    return f"{label}: {change} ({effect.estimate:+.4g}, {interval})"


def decide(
    srm: SRMResult, primary: Effect, guardrails: dict[str, tuple[MetricSpec, Effect]]
) -> Decision:
    """Combine the randomisation check, the primary metric (higher is better) and guardrails."""
    changes = {
        name: _change(effect, spec.good_direction) for name, (spec, effect) in guardrails.items()
    }
    reasons = [_reason("primary metric", primary, _change(primary, "increase"))]
    reasons += [
        _reason(f"guardrail {name}", effect, changes[name])
        for name, (_, effect) in guardrails.items()
    ]

    verdict = recommend(srm, primary)
    broken = [name for name, change in changes.items() if change == "worse"]
    if srm.passed and broken:
        verdict = f"Don't ship: guardrail {', '.join(broken)} got worse."
    return Decision(verdict, reasons)
