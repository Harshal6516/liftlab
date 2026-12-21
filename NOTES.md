# LiftLab notes

My own explanation of each design decision, written after each task.

## Decisions to explain

- SRM fails at p < 0.001, not 0.05. Why?
- Metrics are defined in SQL files, not in pandas. Why?
- Every metric is per customer randomised, never per buyer. Why?
- Spend gets a bootstrap interval as well as a Welch interval. Why?
- With zero conversions in both arms, the interval is not (0, 0). Why?
- A 95% interval that includes zero does not prove "no effect". Why?

## Facts recorded during the build

- Criteo's original download host no longer exists, so `data/download.py` uses Criteo's
  official Hugging Face dataset (`criteo/criteo-uplift`), same v2.1 file name.
- Hillstrom arms: 21,307 men's email, 21,387 women's email, 21,306 no email (64,000 in total).
- Change from the plan (Task 2): when both rates are exactly 0 or 1, the normal formula gives a
  zero-width interval, so 1 of 1 vs 0 of 1 customers would say "Ship". `proportion_effect` uses
  the Agresti-Caffo adjustment in that case only.
- Effects and intervals were cross-checked against statsmodels on the full Hillstrom data.
