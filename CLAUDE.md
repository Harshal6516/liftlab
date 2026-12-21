# LiftLab

Experimentation and uplift workbench on the Hillstrom and Criteo randomised experiments.
Read `SPEC.md` and the plan in `docs/superpowers/plans/`. Where they disagree, the plan wins.

## Stack

Python 3.11, uv, DuckDB (SQL metrics), Polars (Criteo), pandas, SciPy, statsmodels, CausalML,
LightGBM, Streamlit, Plotly. No Docker, cloud database or orchestrator.

## Layout

- `data/download.py`: download scripts; raw files go to `data/raw/` (git-ignored)
- `sql/`: metric definitions
- `liftlab/`: library code
- `scripts/`: produce RESULTS.md sections and artifacts
- `app/`: Streamlit app; reads artifacts, never trains
- `tests/`: pytest

## Commands

- Tests: `uv run pytest`
- Lint: `uv run ruff check` and `uv run ruff format`
- Data: `uv run python -m data.download hillstrom`

## Rules

- Work on one milestone at a time.
- Write or update tests before code.
- Never commit secrets or real personal data.
- Ask before adding a new dependency.
- Record every measured number in RESULTS.md with the command that produced it.
- Seed all randomness (default 42).
- Criteo `exposure` is never a feature: it is measured after treatment.
- CUPED uses `history` only, because it is measured before the experiment.
