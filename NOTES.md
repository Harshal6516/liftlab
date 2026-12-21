# LiftLab notes

My own explanation of each design decision, written after each task.

## Decisions to explain

- SRM fails at p < 0.001, not 0.05. Why?
- Metrics are defined in SQL files, not in pandas. Why?
- Every metric is per customer randomised, never per buyer. Why?
- Spend gets a bootstrap interval as well as a Welch interval. Why?
- With zero conversions in both arms, the interval is not (0, 0). Why?
- A 95% interval that includes zero does not prove "no effect". Why?
- Segments are corrected together, across both emails. Why not one correction per table?
- "Significant in segment A, not in B" does not mean A and B differ. Why?
- The A/A check first failed at 3.7%. Why was it right not to just change the seed?
- CUPED removed only 0.04% of the variance in spend. Why, and when would it work well?
- Why must the CUPED covariate be measured before the experiment?

## Facts recorded during the build

- Criteo's original download host no longer exists, so `data/download.py` uses Criteo's
  official Hugging Face dataset (`criteo/criteo-uplift`), same v2.1 file name.
- Hillstrom arms: 21,307 men's email, 21,387 women's email, 21,306 no email (64,000 in total).
- Change from the plan (Task 2): when both rates are exactly 0 or 1, the normal formula gives a
  zero-width interval, so 1 of 1 vs 0 of 1 customers would say "Ship". `proportion_effect` uses
  the Agresti-Caffo adjustment in that case only.
- Effects and intervals were cross-checked against statsmodels on the full Hillstrom data.
- Change from the plan (Task 3): the A/A check runs 10,000 simulations, not 1,000. With 1,000 and
  seed 42 it gave 3.7% and failed. The engine's exact false-positive rate for this setup is 5.003%
  (summed over all possible outcomes), and a correct engine fails a 1,000-run check about 13% of
  the time. The 4-6% limits and the seed did not change.
- CUPED finding (Task 4): variance removed is the squared correlation between the covariate and the
  outcome. `history` correlates only 0.02 with two-week spend, and 99.1% of customers spent nothing,
  so CUPED barely helps here. On simulated data where the past predicts the outcome, the same code
  removes about 80%. The resume must not claim a CUPED gain on Hillstrom.
- The CUPED estimates match a regression of spend on treatment and history to under $0.001.
