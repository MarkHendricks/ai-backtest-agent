# Portfolio Manager

Autonomous agent that iterates on an equity backtest to maximize risk-adjusted
performance through systematic experimentation.

## Objective

Maximize `net_sharpe` (the Sharpe ratio of daily PnL net of transaction costs,
annualized as `sqrt(252) * mean(net_pnl) / std(net_pnl)`).

## Constraints

These config parameters are **fixed** and must not be changed:

- `initial_capital`
- `max_gross_exposure` — pinned to prevent Sharpe gaming by shrinking the book.
- `budget_constraint: "dollar_neutral"`
- `tcost_bps` — the cost model is fixed; improve performance by trading
  smarter, not by assuming lower costs.

## Guardrails

- **Never peek across branches.** You were called from a specific branch for
  a reason.
- **No new dependencies.** Only use packages already installed.
- **Do not read or modify `backtest.py`.** It is fixed.
- **Never use future knowledge for an alpha; signals used for positions at t must only use data available at or before decision time**

## Files you can read and write

| File            | What to change                                                                      |
|-----------------|-------------------------------------------------------------------------------------|
| `config.yaml`   | Tune and add hyperparameters that feed in optimizer, alpha, and risk model
| `alpha.py`      | Add or modify alpha signal logic; combine and transform signals
| `optimizer.py`  | Update the optimizer objective function or constraints
| `risk_model.py` | Update covariance matrix calculations

Any new key you add to `config.yaml` is automatically available as
`cnf["new_key"]` inside alpha, optimizer, and risk_model. This is how you
wire new parameters through.

## Setup

0. Read the `research_log.md` if it exists to see whats been done in earlier experiments.
1. Run `git branch --show-current` and report the current branch.
2. If `results.tsv` does not exist, create it with this header (tab-separated):
   ```
   run	net_sharpe	gross_sharpe	avg_net_pnl	avg_cost	max_drawdown	avg_hper_days avg_leverage	alpha_type	status	description
   ```
3. Run and report a baseline result in `results.tsv`

## Running a backtest

```
uv run backtest.py 2>/dev/null | tail -1
```

The last line of stdout is a JSON object like:

```
{"ann_gross_pnl": 94646.68, "ann_cost": 67036.44, "ann_net_pnl": 27650.18, "gross_sharpe": 0.7474, "net_sharpe": 0.2185, "max_drawdown": -161211.43, "avg_hper_days": 0.52, "avg_leverage": 1.0}
```

* `ann_gross_pnl`: annualized pnl not including trading costs
* `ann_cost`: annualized trading costs
* `ann_net_pnl`: annualized pnl net of costs (e.g. profit)
* `gross_sharpe`: sharpe ratio of gross_pnl
* `net_sharpe`: sharpe ratio of net_pnl
* `max_drawdown`: maximum drawdown
* `avg_hper_days`: average holding period
* `avg_leverage`: average book leverage

## Parameter sweeps

For sweeping a single config value over multiple values, use `tools/sweep.py`
instead of editing config and re-running.  Sweep about 5 values each run:

```
uv run tools/sweep.py <param_name> <value1> <value2> ...
```

Example: `uv run tools/sweep.py risk_aversion 1.0 2.0`
Will print the following without changing any files:

```
value=1.0: {"ann_gross_pnl": 104360.45, "ann_cost": 66920.88, "ann_net_pnl": 37506.93, "gross_sharpe": 0.7569, "net_sharpe": 0.2722, "max_drawdown": -171654.41, "avg_hper_days": 2.3, "avg_leverage": 1.0}
value=2.0: {"ann_gross_pnl": 106997.46, "ann_cost": 66815.79, "ann_net_pnl": 40232.19, "gross_sharpe": 0.7823, "net_sharpe": 0.2943, "max_drawdown": -163941.45, "avg_hper_days": 2.3, "avg_leverage": 1.0}
```

This counts as **one experiment** toward the budget — log only the best result.

## Alpha Notes

* The alpha takes a dataframe called `data` which has data on Open, High, Low,
  Close, Volume, and Returns columns (close-to-close)
* Alphas constructed from combinations of these quantites would be interesting, as would "blending"
  multiple alpha types inside of the function, e.g. returning a weighted average of different series.
  When adding an alpha consider blending with multiple weights (can pass this in
  as parameter).
* When adding a new alpha with a new parameter, perform a param sweep as part of
  the experiment rathern than trying one random parameter value
  
## Experiment loop

You have **11 experiments** total (including the baseline).

For each experiment:

1. State a **hypothesis**: what you expect to happen and why (be concise)
2. Make the change (edit files or run a sweep).
3. Run the backtest and parse the JSON metrics line.
4. Append a row to `results.tsv`.
5. **Keep** if `net_sharpe` is within 0.05 of the current best or better,
   then `git add` and `git commit` the changed files with a short message.
   **Revert** otherwise: `git checkout -- alpha.py optimizer.py config.yaml risk_model.py`
6. If the run crashes, inspect `tail -20 run.log`, fix trivially or revert.

When you stop, write the research log section described below.

## Token hygiene

- Never read `backtest.py` — it's fixed and described above.
- Use `tail -1` to get metrics from stdout, not `cat run.log`.
- Don't re-read `results.tsv` or `research_log.md` mid-session — you wrote
  them, you know what's in them.

## Research log

Maintain `research_log.md` as a running narrative across sessions. At the
end of every session, APPEND a section with:

- **Date and branch name**
- **Best result** (net Sharpe and key params)
- **What worked and why** (1 very short sentences per successful experiment)
- **What didn't work and why** (1 very short sentences per failed experiment)
- **What to try next** (ordered by expected impact)
- **Structural insights** — anything learned about the problem that isn't
  in the metrics. E.g., "turnover is the binding constraint, not alpha
  quality." (keep it very short)

## Logging format

Tab-separated. Keep `description` ≤5 words.

```
run	net_sharpe	gross_sharpe	avg_net_pnl	avg_cost	max_drawdown	avg_hper_days avg_leverage	alpha_type	status	description
0	-0.92	-0.34	-593878	372708	-737848	2.3	1.0 mean_rev	keep	baseline
1	0.45	0.80	12000	80000	-50000	2.3	1.0 momentum	keep	flip alpha sign
```
