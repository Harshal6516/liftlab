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
- What are power and the minimum detectable effect, in one sentence each?
- Why is it circular to judge a test's size by the effect that same test found?
- Why can a guardrail showing "no clear change" still hide some harm?
- Why does checking daily and stopping at the first p < 0.05 give far more than 5% false winners?
- Why are the O'Brien-Fleming limits so strict early and close to 1.96 at the end?
- What do you give up by using these limits instead of testing once at the end?
- What is the difference between a "likely buyer" and a "persuadable" customer?
- Why might the likely-buyer model beat uplift models on conversions but not on visits?
- Sending everyone the men's email beat picking per customer. What would you tell the manager?
- Why does the simulator count extra sales instead of all sales by the contacted customers?
- The random strategy earned the most of the three that fit the budget. Does that prove random is best?
- Targeting pays on Criteo but not clearly on Hillstrom. What is different about the two?
- The memo recommends emailing everyone. What would change your mind?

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
  removes about 80%. There is no CUPED gain to claim on Hillstrom.
- The CUPED estimates match a regression of spend on treatment and history to under $0.001.
- Planning (Task 5): Hillstrom could reliably detect a rise in conversion of 0.22 points. The plan
  asked whether it was powered for the observed effect; RESULTS.md answers with the detectable rise
  instead, because using the observed effect is circular.
- A simulation test confirms the sample-size formula: tests of the planned size find a real effect
  about 80% of the time.
- Limit: a guardrail blocks shipping only when its whole 95% interval is on the bad side. A stricter
  version would set the largest acceptable harm in advance (a non-inferiority test).
- Changes from the plan (Task 6):
  - The stopping limits are computed by numerical integration, not simulation. The first of 14 looks
    may spend about 1 in 10^16, which 200,000 simulated paths cannot measure.
  - The plan's spending formula used the full 5% at once. The standard tables apply it to 2.5% per
    side, so the code does too, and it matches the published limits for 1, 2 and 5 looks. Both
    versions keep false winners at 5%.
  - The plan guessed the last limit would be at most 2.10. It is 2.103, so the test allows 2.11.
  - The study runs 10,000 simulated tests, not 1,000, for the same reason as the A/A check.
- The chart uses matplotlib, which CausalML already installs. It is not listed in pyproject.toml.
- Uplift findings (Task 7):
  - Full Criteo: the X-learner beats the likely-buyer model on visits (Qini 0.367 vs 0.343) and loses
    on conversions (0.360 vs 0.410). Both gaps have intervals that exclude zero. Always
    report both results together.
  - Hillstrom has only 174 buyers in the test set, so conversion rankings are mostly noise. Picking
    an email per customer did worse than sending everyone the men's email.
  - Model settings were fixed in advance. They were not tuned after seeing test results.
- Full Criteo run: 870 seconds, 3.8 GB peak memory (13,979,592 users, one Windows laptop).
- Bug found by the split check: asking for 1,000,000 sampled users returned 577, because group size x
  sample size overflowed Polars' 32-bit lengths. Fixed, with a regression test.
- Additions to the plan (Task 7): bootstrap intervals for Qini and for the gap to the likely-buyer
  model, because a single Qini number hides how noisy it is.
- Criteo download: the connection to Hugging Face was often reset. The file was fetched with curl and
  its SHA-256 matches the published one (2716e1bf...f616dc).
- Profit findings (Task 8), men's email, Rs 50,000 budget:
  - Neither the uplift nor the likely-buyer ranking is clearly better than random. The ranges are
    wide because only 174 test customers bought something. There is no
    extra profit to claim.
  - Break-even: at Rs 10 per contact, emailing everyone pays only if an extra sale earns at least
    about Rs 1,490 (10 / 0.0067 extra sales per customer).
  - Rs 10 per contact and Rs 2,500 per sale are assumptions, chosen before seeing any result.
- Choices in Task 8: "random" uses the average effect of all test customers, not one random draw,
  which would be judged on luck. The uplift strategy uses the X-learner, as the spec says, and was
  not switched after seeing the scores. A budget too small to estimate an effect gives an error.
- App (Task 9):
  - Added to the plan: a Criteo campaign. The app reads a small summary (1,000 ranked groups per
    model, four counts each) instead of 4.2 million rows. Tests show it matches row-level results.
  - Criteo, Rs 50,000 budget, audience of 100,000: likely buyers +Rs 1.14 lakh, highest uplift
    +Rs 1.02 lakh, random -Rs 0.36 lakh. The first two ranges overlap; both clearly beat random.
  - The example is a 5,000-customer Hillstrom sample. Visits are its main outcome because purchases
    are too rare in a sample that small.
- Why uplift lost to likely buyers on Criteo conversions, in part: the X-learner ranks some frequent
  buyers in its bottom 1%, as if ads put them off. Ads actually raised their conversions by 0.47
  points (+/- 0.31).
- Full Criteo run repeated on 2026-12-22: RESULTS.md came out identical.
- Final review (Task 10), by a fresh reviewer. Fixed, each with a test that failed first:
  - Blank cells in any chosen column used to change the decision and the split check. Now the split
    is checked on everyone assigned, and blanks only affect the outcome or table they belong to.
  - Three buyers out of 3 against 0 out of 3 used to say "Ship". With few successes or failures the
    p-value now comes from Fisher's exact test, and a decision needs the interval and p to agree.
  - An outcome with no variation used to say "Ship" with p = 1. It now says there is not enough
    information.
  - The memo now says that emailing everyone could lose money.
  - The app now reads True/False outcomes and semicolon-separated files.
- Known gaps: no covariate balance table (the spec asks for one; the plan dropped it), and an ID column
  can be picked as the main outcome when a file has no 0/1 column.
