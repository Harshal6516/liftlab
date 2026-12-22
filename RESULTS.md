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

<!-- uplift_hillstrom:start -->
## uplift_hillstrom

Models were trained on 70% of customers and scored on the other 30%. Qini is normalised: 0 is no better than random, higher is better. Intervals come from resampling the test customers, so they leave out the luck of the training split. A difference counts as real only if its interval excludes zero.

Test customers: 19,201, of whom 174 bought something.

| Outcome | Model | Qini (95% CI) | Qini minus likely buyers (95% CI) | AUUC | Uplift in top 10% | Top 20% | Top 30% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Men's email: visit | T-learner | +0.024 (-0.020 to +0.072) | -0.049 (-0.095 to -0.002) | 0.523 | +8.54 pp | +8.76 pp | +8.21 pp |
| Men's email: visit | X-learner | +0.020 (-0.024 to +0.067) | -0.053 (-0.098 to -0.009) | 0.517 | +9.63 pp | +7.85 pp | +7.79 pp |
| Men's email: visit | Likely buyers | +0.073 (+0.027 to +0.115) | – | 0.570 | +9.83 pp | +10.68 pp | +9.87 pp |
| Men's email: visit | Random | -0.001 (-0.044 to +0.045) | -0.074 (-0.136 to -0.013) | 0.500 | +8.17 pp | +7.53 pp | +7.36 pp |
| Women's email: visit | T-learner | +0.119 (+0.044 to +0.212) | +0.006 (-0.070 to +0.089) | 0.617 | +8.34 pp | +7.79 pp | +6.53 pp |
| Women's email: visit | X-learner | +0.144 (+0.066 to +0.236) | +0.031 (-0.045 to +0.118) | 0.644 | +7.77 pp | +7.43 pp | +7.96 pp |
| Women's email: visit | Likely buyers | +0.113 (+0.040 to +0.185) | – | 0.611 | +8.93 pp | +7.39 pp | +6.78 pp |
| Women's email: visit | Random | +0.070 (-0.005 to +0.155) | -0.043 (-0.148 to +0.065) | 0.566 | +8.44 pp | +6.30 pp | +4.99 pp |
| Men's email: conversion | T-learner | +0.044 (-0.106 to +0.245) | +0.001 (-0.099 to +0.121) | 0.541 | +1.39 pp | +0.72 pp | +0.66 pp |
| Men's email: conversion | X-learner | -0.069 (-0.242 to +0.086) | -0.113 (-0.260 to -0.001) | 0.429 | +0.99 pp | +0.91 pp | +0.65 pp |
| Men's email: conversion | Likely buyers | +0.043 (-0.111 to +0.222) | – | 0.540 | +1.57 pp | +1.08 pp | +0.79 pp |
| Men's email: conversion | Random | +0.096 (-0.036 to +0.272) | +0.053 (-0.165 to +0.265) | 0.597 | +0.83 pp | +1.01 pp | +1.33 pp |
| Women's email: conversion | T-learner | +0.066 (-0.277 to +1.259) | -0.129 (-0.670 to +0.336) | 0.569 | +1.24 pp | +0.95 pp | +0.64 pp |
| Women's email: conversion | X-learner | +0.088 (-0.221 to +1.448) | -0.107 (-0.683 to +0.420) | 0.590 | +1.25 pp | +1.01 pp | +0.84 pp |
| Women's email: conversion | Likely buyers | +0.195 (-0.106 to +1.399) | – | 0.701 | +1.10 pp | +0.90 pp | +0.79 pp |
| Women's email: conversion | Random | -0.081 (-0.897 to +0.303) | -0.277 (-2.096 to +0.100) | 0.416 | +0.59 pp | +0.15 pp | +0.04 pp |

Command: `uv run python scripts/run_uplift.py --dataset hillstrom`
<!-- uplift_hillstrom:end -->

<!-- hillstrom_policy:start -->
## hillstrom_policy

Extra purchases per 1,000 customers, compared with sending no email, estimated on the 19,201 test customers. Each policy uses predicted uplift in conversion and sends nothing when neither email is predicted to help.

| Policy | Who gets what | Extra purchases (95% CI) | Versus one email for all |
| --- | --- | --- | --- |
| Send everyone the men's email | 100% mens, 0% womens, 0% none | +6.7 (+3.6 to +10.1) | – |
| T-learner picks per customer | 58% mens, 29% womens, 13% none | +4.7 (+2.0 to +7.8) | -2.1 (-4.5 to +0.3) |
| X-learner picks per customer | 58% mens, 30% womens, 12% none | +3.7 (+1.2 to +6.8) | -3.0 (-5.6 to -0.6) |

Command: `uv run python scripts/run_uplift.py --dataset hillstrom`
<!-- hillstrom_policy:end -->

<!-- uplift_criteo_sample:start -->
## uplift_criteo_sample

1,000,000 users: 850,000 shown ads, 150,000 not. Sampling keeps the original split, so the split is checked on the full data.

Models were trained on 70% of customers and scored on the other 30%. Qini is normalised: 0 is no better than random, higher is better. Intervals come from resampling the test customers, so they leave out the luck of the training split. A difference counts as real only if its interval excludes zero.

Test users: 299,999, of whom 875 converted.

| Outcome | Model | Qini (95% CI) | Qini minus likely buyers (95% CI) | AUUC | Uplift in top 10% | Top 20% | Top 30% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| visit | T-learner | +0.294 (+0.215 to +0.372) | -0.026 (-0.103 to +0.066) | 0.791 | +5.74 pp | +3.92 pp | +2.89 pp |
| visit | X-learner | +0.337 (+0.275 to +0.427) | +0.018 (-0.056 to +0.112) | 0.834 | +6.32 pp | +4.29 pp | +3.02 pp |
| visit | Likely buyers | +0.319 (+0.281 to +0.346) | – | 0.817 | +4.32 pp | +3.93 pp | +2.95 pp |
| visit | Random | -0.025 (-0.075 to +0.016) | -0.344 (-0.399 to -0.287) | 0.475 | +1.29 pp | +1.09 pp | +0.98 pp |
| conversion | T-learner | +0.249 (+0.097 to +0.444) | -0.161 (-0.307 to +0.029) | 0.747 | +0.73 pp | +0.42 pp | +0.30 pp |
| conversion | X-learner | +0.150 (-0.007 to +0.266) | -0.260 (-0.408 to -0.141) | 0.648 | +0.58 pp | +0.34 pp | +0.26 pp |
| conversion | Likely buyers | +0.411 (+0.351 to +0.450) | – | 0.907 | +0.82 pp | +0.53 pp | +0.35 pp |
| conversion | Random | -0.086 (-0.239 to +0.033) | -0.497 (-0.642 to -0.381) | 0.414 | +0.14 pp | +0.10 pp | +0.09 pp |

Command: `uv run python scripts/run_uplift.py --dataset criteo --sample 1000000`
<!-- uplift_criteo_sample:end -->

<!-- uplift_criteo_full:start -->
## uplift_criteo_full

13,979,592 users: 11,882,655 shown ads, 2,096,937 not. Split check against 85/15: p = 0.999 (passed).

Models were trained on 70% of customers and scored on the other 30%. Qini is normalised: 0 is no better than random, higher is better. Intervals come from resampling the test customers, so they leave out the luck of the training split. A difference counts as real only if its interval excludes zero.

Test users: 4,193,878, of whom 12,232 converted.

| Outcome | Model | Qini (95% CI) | Qini minus likely buyers (95% CI) | AUUC | Uplift in top 10% | Top 20% | Top 30% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| visit | T-learner | +0.342 (+0.320 to +0.359) | -0.001 (-0.019 to +0.018) | 0.839 | +6.03 pp | +3.83 pp | +2.86 pp |
| visit | X-learner | +0.367 (+0.351 to +0.382) | +0.024 (+0.008 to +0.041) | 0.863 | +6.42 pp | +3.97 pp | +2.92 pp |
| visit | Likely buyers | +0.343 (+0.336 to +0.351) | – | 0.840 | +5.27 pp | +3.75 pp | +2.89 pp |
| visit | Random | +0.006 (-0.010 to +0.020) | -0.337 (-0.354 to -0.320) | 0.506 | +1.12 pp | +1.05 pp | +1.05 pp |
| conversion | T-learner | +0.294 (+0.256 to +0.334) | -0.116 (-0.155 to -0.072) | 0.791 | +0.72 pp | +0.44 pp | +0.31 pp |
| conversion | X-learner | +0.360 (+0.330 to +0.383) | -0.050 (-0.081 to -0.026) | 0.857 | +0.80 pp | +0.46 pp | +0.33 pp |
| conversion | Likely buyers | +0.410 (+0.395 to +0.423) | – | 0.907 | +0.84 pp | +0.50 pp | +0.36 pp |
| conversion | Random | +0.002 (-0.027 to +0.030) | -0.408 (-0.435 to -0.379) | 0.502 | +0.11 pp | +0.12 pp | +0.11 pp |

Command: `uv run python scripts/run_uplift.py --dataset criteo --full`
<!-- uplift_criteo_full:end -->

<!-- roi_fixed_budget:start -->
## roi_fixed_budget

Men's email, 12,784 test customers. Budget ₹50,000, cost per contact ₹10, profit per extra sale before contact costs ₹2,500. The cost and the profit per sale are assumptions, not Hillstrom data.

| Who is contacted | Customers | Spend | Extra sales | Profit (95% range) | Profit versus random (95% range) |
| --- | --- | --- | --- | --- | --- |
| Highest uplift (X-learner) | 5,000 | ₹50,000 | 27.8 | ₹19,520 (-₹44,738 to ₹78,632) | -₹14,569 (-₹69,023 to ₹30,581) |
| Likely buyers | 5,000 | ₹50,000 | 29.2 | ₹22,938 (-₹40,175 to ₹92,855) | -₹11,152 (-₹60,265 to ₹40,817) |
| Everyone | 12,784 | ₹127,840 (over budget) | 86.0 | ₹87,160 (-₹13,111 to ₹197,414) | ₹53,071 (-₹7,983 to ₹120,202) |
| Random customers | 5,000 | ₹50,000 | 33.6 | ₹34,089 (-₹5,128 to ₹77,211) | – |

"Everyone" ignores the budget, so compare it with the others by profit per rupee, not by total profit.

Command: `uv run python scripts/run_roi.py`
<!-- roi_fixed_budget:end -->

<!-- roi_fixed_budget_criteo:start -->
## roi_fixed_budget_criteo

Criteo ads, same inputs, for an audience of 100,000. Effects are measured on 4.2 million held-out users. Criteo altered the data before publishing it, so compare the strategies and do not read the sales as real campaign figures.

| Who is contacted | Customers | Spend | Extra sales | Profit (95% range) |
| --- | --- | --- | --- | --- |
| Highest uplift (X-learner) | 5,000 | ₹50,000 | 60.8 | ₹101,976 (₹74,294 to ₹129,741) |
| Likely buyers | 5,000 | ₹50,000 | 65.7 | ₹114,313 (₹86,764 to ₹143,615) |
| Everyone | 100,000 | ₹1,000,000 (over budget) | 115.2 | -₹712,092 (-₹741,726 to -₹680,198) |
| Random customers | 5,000 | ₹50,000 | 5.8 | -₹35,605 (-₹37,086 to -₹34,010) |

Command: `uv run python scripts/run_roi.py`
<!-- roi_fixed_budget_criteo:end -->
