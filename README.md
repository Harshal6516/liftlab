# LiftLab

[![CI](https://github.com/Harshal6516/liftlab/actions/workflows/ci.yml/badge.svg)](https://github.com/Harshal6516/liftlab/actions/workflows/ci.yml)

**Read an A/B test correctly, then decide who should get the campaign.**

**[Try the live app](https://liftlab-harshal.streamlit.app/)** (if it is asleep, wake it and give it a minute)

LiftLab does two jobs on two real randomised experiments: the Hillstrom email test (64,000 customers)
and the Criteo ad test (13.9 million users).

1. **Read an experiment.** Was the split healthy? Is the effect real? Did anything important get
   worse? Should we ship?
2. **Plan a campaign.** With a limited budget, does targeting people by uplift beat targeting likely
   buyers, or picking at random?

## What I found

| Question | Answer | Source |
|---|---|---|
| Does the email work? | Yes. The men's email added 0.68 points to the purchase rate (0.50 to 0.86) and the women's 0.31 (0.15 to 0.47). | [effects](RESULTS.md#effects_hillstrom) |
| Which email, and to whom? | The men's email, to everyone. Picking an email per customer did not do better. | [policy](RESULTS.md#hillstrom_policy), [memo](reports/readout_hillstrom.md) |
| Does the engine raise false alarms? | At the rate it should: 5.0% in 10,000 simulated tests with no real effect. | [A/A check](RESULTS.md#aa_check) |
| What does peeking do? | Checking daily and stopping at the first p < 0.05 raised false winners to 22.5%. O'Brien–Fleming limits brought them back to 5.3% (simulation). | [peeking](RESULTS.md#peeking) |
| Does CUPED help here? | No. It removed 0.04% of the variance, because past spending barely predicts two weeks of spending. | [CUPED](RESULTS.md#cuped_hillstrom) |
| Does uplift beat a likely-buyer model? | On Criteo visits, the X-learner did (Qini 0.367 vs 0.343) and the T-learner tied. On rare conversions, both lost (best 0.360 vs 0.410). | [Criteo](RESULTS.md#uplift_criteo_full) |
| Does targeting pay? | On Criteo, yes: ₹50,000 spent on either ranking made a profit, while random targeting lost money. On Hillstrom, there was too little data to tell. The cost per contact and profit per sale are assumptions. | [Criteo](RESULTS.md#roi_fixed_budget_criteo), [Hillstrom](RESULTS.md#roi_fixed_budget) |

![Checking daily and stopping early creates false winners](reports/figures/peeking.png)

Every number is in [RESULTS.md](RESULTS.md) with the command that produced it.

## How it works

```mermaid
flowchart LR
    H[Hillstrom CSV] --> D[DuckDB: metrics in SQL]
    C[Criteo CSV] --> P[Polars loader]
    D --> E[Experiment engine:<br/>split check, effects, CUPED,<br/>segments, sequential limits]
    D --> U[Uplift models:<br/>T-learner, X-learner,<br/>likely buyers]
    P --> U
    U --> R[Campaign profit simulator]
    E --> A[Streamlit app]
    R --> A
    E --> M[RESULTS.md]
    U --> M
    R --> M
```

- `liftlab/`: the library. Statistics, models, planning and profit.
- `sql/`: metric definitions, always per customer randomised.
- `scripts/`: produce RESULTS.md, the chart and the small files the app reads.
- `app/`: the app. It never trains models or opens the raw data.

## Run it

You need [uv](https://docs.astral.sh/uv/). The app works straight away, with no downloads:

```
uv sync
uv run streamlit run app/streamlit_app.py
```

To reproduce the Hillstrom results (a few minutes):

```
uv run python -m data.download hillstrom
uv run python scripts/run_readout.py
uv run python scripts/run_planning.py
uv run python scripts/run_peeking.py
uv run python scripts/run_uplift.py --dataset hillstrom
uv run python scripts/run_roi.py
```

To reproduce the Criteo results (a 311 MB download, then about 15 minutes and 4 GB of memory):

```
uv run python -m data.download criteo
uv run python scripts/run_uplift.py --dataset criteo --sample 1000000
uv run python scripts/run_uplift.py --dataset criteo --full
uv run python scripts/run_roi.py
```

Run the tests with `uv run pytest`.

## Limits

- Hillstrom is a US shop in 2008, followed for two weeks, with no unsubscribe data.
- Criteo altered its data before publishing it. Compare strategies; do not read its sales as real.
- Intervals for the uplift models leave out the luck of the training split.

## Data

- Hillstrom: [MineThatData E-Mail Analytics Challenge](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html), by Kevin Hillstrom.
- Criteo: [Criteo Uplift Prediction Dataset](https://huggingface.co/datasets/criteo/criteo-uplift), by
  Criteo AI Lab, licensed CC BY-NC-SA 4.0 (non-commercial use only). The Criteo summary in
  `artifacts/` is derived from it and carries the same licence.

Raw data is not stored in this repository. `artifacts/` holds a 5,000-customer Hillstrom sample,
model scores for Hillstrom test customers, and summary counts for Criteo.
