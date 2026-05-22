# Backtest Project

## What this is
Pedagogical mean-variance backtest on daily US equity returns.
Constant-GMV framework: weights are fractions of fixed `initial_capital`.

## File roles
- `backtest.py` — DO NOT MODIFY OR READ. Runs the simulation loop.
- `alpha.py` — Signal generation. Must be purely backward-looking.
- `optimizer.py` — Portfolio optimizer. Uses cvxpy with CLARABEL solver.
- `risk_model.py` — Covariance estimation.
- `config.yaml` — Hyperparameters.
- `data.csv` — Daily returns in long format (date, security_name, return).

**Only read OR modify alpha.py, optimizer.py, risk_model.py, config.yaml**

## Data
- ~4 years of daily returns (2022-2026), large-cap US equities.
- Returns are in decimal (0.01 = 1%).
- Universe is ~50 stocks (check data.csv for exact count).

## Running
```bash
uv run backtest.py > run.log 2>&1
```
Last line of stdout is JSON metrics. Parse that.

## Key interfaces
- `alpha(returns_wide, cfg) -> pd.DataFrame` same shape as input
- `compute_rolling_cov(returns_wide, cfg) -> dict[datetime, np.ndarray]`
- `optimize_weights(alpha, Sigma, cfg, prev_weights) -> np.ndarray`
