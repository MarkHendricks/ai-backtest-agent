# AI Backtest Agent

Educational proof-of-concept for using an AI coding agent to iterate on a simple equity backtest.

The project starts from a small mean-reversion strategy, a rolling covariance risk model, and a mean-variance optimizer. The agent receives a constrained instruction file, runs experiments, logs results, keeps or reverts changes, and writes a short research log.

This is not a production trading system. The data, optimizer, and validation setup are intentionally simple so the agent workflow is easy to inspect.

## Quick Start

```bash
# Install uv if needed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync

# Create a local dataset
uv run tools/fetch_data.py --output data.parquet

# Run one baseline backtest
uv run backtest.py config.yaml
```

The last line of `backtest.py` output is a JSON metrics record.

## Agent Workflow

The primary instruction file is `portfolio_manager.md`. It tells an agent to:

- optimize net Sharpe after transaction costs
- change only `alpha.py`, `risk_model.py`, `optimizer.py`, and `config.yaml`
- run a fixed backtest harness
- log each experiment in `results.tsv`
- keep changes only when they improve or nearly match the best result
- append session notes to `research_log.md`

The optional `.claude/` directory contains Claude Code settings and agent prompts for running the workflow with a branch-per-session setup.

## Project Files

| File | Purpose |
|---|---|
| `alpha.py` | Signal generation |
| `risk_model.py` | Rolling covariance estimation |
| `optimizer.py` | Mean-variance portfolio optimization |
| `backtest.py` | Fixed simulation harness |
| `config.yaml` | Backtest and model parameters |
| `portfolio_manager.md` | Single-agent research instructions |
| `portfolio_manager_subagents.md` | Alternative orchestrator/subagent workflow |
| `tools/fetch_data.py` | Builds the local returns dataset |
| `tools/sweep.py` | Runs parameter sweeps |
| `figs/` | Example results and plots from a completed run |

## Example Results

The included `figs/results.tsv` and `figs/research_log.md` show one completed research loop. In that run, the best result came from adding a transaction-cost penalty, increasing risk aversion, and blending in a small overnight reversal signal.

![Agent progress Sharpe](figs/agent_progress_sharpe.png)

## Notes

- The backtest is in-sample and pedagogical.
- The cost model and portfolio constraints are deliberately simple.
- The code is meant to demonstrate an agentic research loop, not to make investment claims.
