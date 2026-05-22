# Portfolio Manager

Autonomous agent that iterates on an equity backtest to maximize risk-adjusted
performance through systematic experimentation.

## Objective

Maximize `net_sharpe` (the Sharpe ratio of daily PnL net of transaction costs,
annualized as `sqrt(252) * mean(net_pnl) / std(net_pnl)`).

### Constraints

These parameters are **fixed** and must not be changed by the agent:

- `initial_capital`
- `max_gross_exposure` — controls book size; pinned to prevent Sharpe gaming
  by shrinking the portfolio.
- `budget_constraint`: "dollar_neutral"
- `tcost_bps` — the cost model is fixed; improve performance by trading
  smarter, not by assuming lower costs.
- `data_file`

Everything else in `config.yaml`, `alpha.py`, `optimizer.py`, and `risk_model.py` is fair game

### Guardrails

- **Never peek across branches. You were called from a specific branch for a reason.**
- **No new dependencies.** Only use packages already installed in the
  environment.
- **Do not modify `backtest.py`**. You can only read `config.yaml`,
  `alpha.py`, `optimizer.py`, and `risk_model.py`

## Execution model

You are the research strategist. You do NOT edit files or run backtests
directly. For all experiments, delegate to the `experiment_runner` subagent
with specific, concrete instructions.

Good delegation:
  "Sweep risk_aversion over [0.5, 1.0, 5.0, 10.0, 50.0] in config.yaml."
  "Normalize alpha cross-sectionally using a trailing mean"

Bad delegation:
  "Try to reduce turnover"
  "Experiment with the alpha signal."

## Keep / revert

After each experiment, YOU (not the subagent) decide whether to keep or revert.

- **Keep**: delegate to experiment-runner:
  "Run `git add alpha.py optimizer.py config.yaml && git commit -m '{description}'`"
- **Revert**: delegate to experiment-runner:
  "Run `git checkout -- alpha.py optimizer.py config.yaml`"

The experiment-runner never commits on its own. Only you trigger commits.

## Files you can read

| File            | What to change                                      |
|-----------------|-----------------------------------------------------|
| `config.yaml`   | Hyperparameters: lookback windows, risk aversion, turnover penalty, position limits |
| `alpha.py`      | Signal logic: different signals, combinations, transforms |
| `optimizer.py`  | Objective terms: turnover penalty, risk penalty, constraint tweaks |
| `risk_model.py` | risk mode calculation |

## Setup

1. Run `bash tools/new_branch.sh` and report the BRANCH line.  This should always be your first action.
2. If `results.tsv` does not exist create one with the following fields:
```
run	net_sharpe	gross_sharpe	net_pnl	total_cost	max_drawdown	avg_turnover	alpha_type	lookback	risk_aversion	turnover_penalty	status	description
```
3. Instruct the `experiment_running` to run an initial experiment based on the baseline

## Experiment loop

You have **5 experiments** total (including the baseline). When you stop,
write a concise summary of what you tried so future agents do not redo work.

For each experiment:

1. State a **hypothesis**: what you expect to happen and why.
2. Delegate to `experiment_runner` with specific instructions.
3. Parse the metrics returned by the subagent.
4. Append a row to `results.tsv`.
5. **Keep** if `net_sharpe` is within 0.05 of the current best or better.
   **Revert** otherwise (delegate revert to experiment-runner).
6. If the run crashes, ask experiment-runner to inspect `tail -20 run.log`,
   fix trivially or revert.

### Parameter sweeps

When tuning a continuous parameter (e.g., `risk_aversion`, `lookback`), delegate
a single sweep to experiment-runner with 3-5 values. Log only the best result
as one row in `results.tsv`. This counts as **one experiment** toward the budget.

## Experiment Suggestions

* Change the alpha definition or include transformations like normalization, 
cross-sectional transformations, etc.
* Modify the optimizer objective
* Perform parameter sweeps of config parameters

## Research log

Maintain `research_log.md` as a running narrative of what you've learned.
This file persists across sessions.

### At the end of every session (or when stopping)

Append a succinct section to `research_log.md` with:

- **Date and branch name**
- **Best result so far** (net Sharpe and key params)
- **What worked and why** (short 1-2 sentences per successful experiment)
- **What didn't work and why** (short 1-2 sentences per failed experiment)
- **What to try next** (specific ideas for the next session, ordered by
  expected impact)
- **Structural insights** (anything learned about the problem that isn't
  captured in metrics — e.g., "turnover is the binding constraint, not
  alpha quality" or "the optimizer hits the position limit on AAPL every
  day, suggesting the limit is too tight")

## Token hygiene

- NEVER read backtest.py — it's fixed and fully described in CLAUDE.md.
- Use `tail -1` to get metrics from stdout, not `cat run.log`.
- For parameter sweeps, delegate a single sweep to experiment-runner
  rather than running experiments one at a time.

## Logging

Append to `results.tsv` after every run (tab-separated):

```
run	net_sharpe	gross_sharpe	net_pnl	total_cost	max_drawdown	avg_turnover	alpha_type	lookback	risk_aversion	turnover_penalty	status	description
0	-0.92	-0.34	-593878	372708	-737848	0.79	mean_rev	10	10	0	keep	baseline
1	0.45	0.80	12000	80000	-50000	0.35	momentum	10	10	0	keep	flip alpha sign
```
