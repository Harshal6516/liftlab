# LiftLab notes

My own explanation of each design decision, written after each task.

## Decisions to explain

- SRM fails at p < 0.001, not 0.05. Why?
- Metrics are defined in SQL files, not in pandas. Why?
- Every metric is per customer randomised, never per buyer. Why?

## Facts recorded during the build

- Criteo's original download host no longer exists, so `data/download.py` uses Criteo's
  official Hugging Face dataset (`criteo/criteo-uplift`), same v2.1 file name.
- Hillstrom arms: 21,307 men's email, 21,387 women's email, 21,306 no email (64,000 in total).
