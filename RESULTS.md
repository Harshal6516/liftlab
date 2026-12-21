# LiftLab results

Every number here is produced by the command listed under it.

<!-- srm_hillstrom:start -->
## srm_hillstrom

Arm sizes: control 21,306, mens 21,307, womens 21,387. Planned split: equal thirds.

Chi-square 0.203, p = 0.904: **passed** (fails below p = 0.001).

Command: `uv run python scripts/run_readout.py`
<!-- srm_hillstrom:end -->

<!-- effects_hillstrom:start -->
## effects_hillstrom

Effect per customer against no email. Spend is in US dollars; pp = percentage points.

| Email | Metric | Effect | 95% CI | Bootstrap 95% CI | p | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Men's email | visit | +7.66 pp | +7.00 pp to +8.32 pp | – | 2.7e-113 | Ship |
| Men's email | conversion | +0.68 pp | +0.50 pp to +0.86 pp | – | 1.5e-13 | Ship |
| Men's email | spend | +$0.77 | +$0.49 to +$1.05 | +$0.51 to +$1.06 | 1.2e-07 | Ship |
| Women's email | visit | +4.52 pp | +3.89 pp to +5.16 pp | – | 1.9e-44 | Ship |
| Women's email | conversion | +0.31 pp | +0.15 pp to +0.47 pp | – | 0.00016 | Ship |
| Women's email | spend | +$0.42 | +$0.17 to +$0.68 | +$0.16 to +$0.68 | 0.0011 | Ship |

Command: `uv run python scripts/run_readout.py`
<!-- effects_hillstrom:end -->

<!-- segments_hillstrom:start -->
## segments_hillstrom

Effect on conversion inside 38 email-segment pairs, with one Benjamini-Hochberg correction across all of them. Significant before correction: 28; after: 27.

A significant segment next to a non-significant one does not prove that the two segments respond differently.

| Email | Segment | Effect | 95% CI (uncorrected) | Adjusted p | Significant |
| --- | --- | --- | --- | --- | --- |
| Men's email | history_segment = 1) $0 - $100 | +0.50 pp | +0.24 pp to +0.76 pp | 0.0004 | yes |
| Men's email | history_segment = 2) $100 - $200 | +0.48 pp | +0.16 pp to +0.81 pp | 0.0073 | yes |
| Men's email | history_segment = 3) $200 - $350 | +0.85 pp | +0.39 pp to +1.30 pp | 0.00067 | yes |
| Men's email | history_segment = 4) $350 - $500 | +0.87 pp | +0.12 pp to +1.62 pp | 0.033 | yes |
| Men's email | history_segment = 5) $500 - $750 | +0.83 pp | +0.16 pp to +1.51 pp | 0.024 | yes |
| Men's email | history_segment = 6) $750 - $1,000 | +2.00 pp | +0.68 pp to +3.32 pp | 0.0062 | yes |
| Men's email | history_segment = 7) $1,000 + | +0.93 pp | -0.87 pp to +2.73 pp | 0.35 | no |
| Men's email | zip_code = Rural | +0.53 pp | +0.02 pp to +1.04 pp | 0.057 | no |
| Men's email | zip_code = Surburban | +0.74 pp | +0.48 pp to +1.01 pp | 3e-07 | yes |
| Men's email | zip_code = Urban | +0.66 pp | +0.38 pp to +0.95 pp | 2.1e-05 | yes |
| Men's email | channel = Multichannel | +1.02 pp | +0.42 pp to +1.61 pp | 0.0018 | yes |
| Men's email | channel = Phone | +0.55 pp | +0.29 pp to +0.80 pp | 0.0001 | yes |
| Men's email | channel = Web | +0.72 pp | +0.45 pp to +0.99 pp | 2e-06 | yes |
| Men's email | newbie = 0 | +0.62 pp | +0.34 pp to +0.90 pp | 4.7e-05 | yes |
| Men's email | newbie = 1 | +0.74 pp | +0.51 pp to +0.97 pp | 1.1e-08 | yes |
| Men's email | mens = 0 | +0.57 pp | +0.32 pp to +0.82 pp | 3.8e-05 | yes |
| Men's email | mens = 1 | +0.77 pp | +0.51 pp to +1.02 pp | 6.1e-08 | yes |
| Men's email | womens = 0 | +0.60 pp | +0.34 pp to +0.86 pp | 2.8e-05 | yes |
| Men's email | womens = 1 | +0.74 pp | +0.49 pp to +0.99 pp | 6.5e-08 | yes |
| Women's email | history_segment = 1) $0 - $100 | +0.38 pp | +0.13 pp to +0.63 pp | 0.0059 | yes |
| Women's email | history_segment = 2) $100 - $200 | +0.37 pp | +0.06 pp to +0.68 pp | 0.03 | yes |
| Women's email | history_segment = 3) $200 - $350 | -0.07 pp | -0.42 pp to +0.28 pp | 0.71 | no |
| Women's email | history_segment = 4) $350 - $500 | -0.22 pp | -0.82 pp to +0.39 pp | 0.51 | no |
| Women's email | history_segment = 5) $500 - $750 | +1.02 pp | +0.33 pp to +1.71 pp | 0.0076 | yes |
| Women's email | history_segment = 6) $750 - $1,000 | +0.87 pp | -0.21 pp to +1.94 pp | 0.15 | no |
| Women's email | history_segment = 7) $1,000 + | +1.13 pp | -0.76 pp to +3.01 pp | 0.28 | no |
| Women's email | zip_code = Rural | +0.33 pp | -0.15 pp to +0.82 pp | 0.21 | no |
| Women's email | zip_code = Surburban | +0.26 pp | +0.03 pp to +0.48 pp | 0.033 | yes |
| Women's email | zip_code = Urban | +0.36 pp | +0.10 pp to +0.62 pp | 0.011 | yes |
| Women's email | channel = Multichannel | +0.71 pp | +0.15 pp to +1.26 pp | 0.021 | yes |
| Women's email | channel = Phone | +0.17 pp | -0.05 pp to +0.40 pp | 0.17 | no |
| Women's email | channel = Web | +0.34 pp | +0.10 pp to +0.59 pp | 0.011 | yes |
| Women's email | newbie = 0 | +0.09 pp | -0.15 pp to +0.34 pp | 0.49 | no |
| Women's email | newbie = 1 | +0.53 pp | +0.31 pp to +0.74 pp | 7.5e-06 | yes |
| Women's email | mens = 0 | +0.51 pp | +0.26 pp to +0.76 pp | 0.00015 | yes |
| Women's email | mens = 1 | +0.15 pp | -0.06 pp to +0.36 pp | 0.21 | no |
| Women's email | womens = 0 | +0.06 pp | -0.15 pp to +0.28 pp | 0.58 | no |
| Women's email | womens = 1 | +0.51 pp | +0.28 pp to +0.75 pp | 6.1e-05 | yes |

Command: `uv run python scripts/run_readout.py`
<!-- segments_hillstrom:end -->

<!-- aa_check:start -->
## aa_check

Simulation: 10,000 A/A tests with no real effect, 10,000 customers per arm. False-positive rate: **5.0%** (expected about 5%; the tests fail outside 4-6%).

Command: `uv run python scripts/run_readout.py`
<!-- aa_check:end -->

<!-- cuped_hillstrom:start -->
## cuped_hillstrom

Effect on spend per customer against no email, before and after adjusting for `history` (spend in the year before the test).

| Email | Plain effect (95% CI) | CUPED effect (95% CI) | Variance removed | Correlation of spend with history | inside_plain_ci |
| --- | --- | --- | --- | --- | --- |
| Men's email | +$0.77 (+$0.49 to +$1.05) | +$0.77 (+$0.48 to +$1.05) | 0.044% | 0.021 | true |
| Women's email | +$0.42 (+$0.17 to +$0.68) | +$0.42 (+$0.17 to +$0.68) | 0.038% | 0.020 | true |

Command: `uv run python scripts/run_readout.py`
<!-- cuped_hillstrom:end -->

<!-- planning_hillstrom:start -->
## planning_hillstrom

Was Hillstrom big enough? With 21,306 customers in the smallest arm and a 0.57% baseline, it could reliably detect a rise in conversion of **+0.22 pp** or more (80% power, 5% significance).

| Email | Observed effect on conversion | Customers per arm to detect it | Same, with CUPED | Customers per arm in the test |
| --- | --- | --- | --- | --- |
| Men's email | +0.68 pp | 3,066 | 3,064 | 21,306 |
| Women's email | +0.31 pp | 11,723 | 11,716 | 21,306 |

Judge the design by the detectable rise above. The table uses effects seen in this same test, so it helps size a follow-up test but does not prove this one was well sized.

Command: `uv run python scripts/run_planning.py`
<!-- planning_hillstrom:end -->

<!-- decision_hillstrom:start -->
## decision_hillstrom

Primary metric: conversion. Guardrails: spend per customer and visits. Conversion and visits are shown as rates (0.01 = 1 percentage point); spend is in US dollars.

**Men's email: Ship: the effect is positive and its 95% CI excludes zero.**

- primary metric: better (+0.006805, 95% CI +0.005 to +0.00861)
- guardrail spend: better (+0.7698, 95% CI +0.4851 to +1.055)
- guardrail visit: better (+0.07659, 95% CI +0.06995 to +0.08323)

**Women's email: Ship: the effect is positive and its 95% CI excludes zero.**

- primary metric: better (+0.003111, 95% CI +0.001499 to +0.004723)
- guardrail spend: better (+0.4244, 95% CI +0.169 to +0.6799)
- guardrail visit: better (+0.04523, 95% CI +0.03889 to +0.05157)

Hillstrom has no unsubscribe data, a guardrail a real email test would need.

Command: `uv run python scripts/run_planning.py`
<!-- decision_hillstrom:end -->

<!-- peeking:start -->
## peeking

Simulation: 10,000 tests with no real effect, 14 days, 1,000 new customers per arm per day, 10% base rate. Every winner here is a false one.

| Stopping rule | False-positive rate |
| --- | --- |
| Check once, on day 14 | 5.3% |
| Check daily, stop at the first p < 0.05 | 22.5% |
| Check daily, stop at the O'Brien-Fleming limit | 5.3% |

The O'Brien-Fleming limit on |z| falls from 8.30 on day 1 to 3.01 on day 7 and 2.10 on day 14; the usual limit is 1.96.

![False winners by day](reports/figures/peeking.png)

Command: `uv run python scripts/run_peeking.py`
<!-- peeking:end -->
