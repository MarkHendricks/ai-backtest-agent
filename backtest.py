#!/usr/bin/env python3
"""
Lightweight daily mean-variance backtest.

Usage:
    python backtest.py                  # uses config.yaml in cwd
    python backtest.py path/to/cfg.yaml

Outputs a single JSON line with performance metrics.

Notebook usage:
    from backtest import load_config, run_backtest
    cfg = load_config("config.yaml")
    results = run_backtest(cfg)
    results["metrics"]     # dict of summary stats
    results["pnl"]         # pd.Series of daily PnL
    results["weights"]     # pd.DataFrame of daily weights

Convention
----------
All output series are indexed by *trade date* (the date the portfolio
decision is made).  The PnL recorded on trade date t is the return
realised on t+1 from the weights chosen on t.  Transaction costs are
booked on the trade date they are incurred.
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Callable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from alpha import alpha
from optimizer import optimize_weights
from risk_model import compute_rolling_cov


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

def load_config(path: str = "config.yaml") -> dict:
    with open(path) as f:
        cfg = yaml.safe_load(f)
    return cfg


# ---------------------------------------------------------------------------
# Main backtest loop
# ---------------------------------------------------------------------------

def run_backtest(
    cfg: dict,
    alpha_fn: Callable = alpha,
    risk_model_fn: Callable = compute_rolling_cov,
    optimizer_fn: Callable = optimize_weights,
) -> dict:
    """Run the backtest and return raw outputs.

    Parameters
    ----------
    cfg:
        Config dict (from load_config).
    alpha_fn:
        Signature: (data: pd.DataFrame, cfg: dict) -> pd.DataFrame
    risk_model_fn:
        Signature: (returns_wide: pd.DataFrame, cfg: dict) -> dict[datetime, np.ndarray]
    optimizer_fn:
        Signature: (alpha: np.ndarray, Sigma: np.ndarray, cfg: dict, prev_weights: np.ndarray) -> np.ndarray

    Returns
    -------
    dict with keys:
        "metrics"  : dict of summary statistics
        "pnl"      : pd.Series of daily gross PnL indexed by trade date
        "costs"    : pd.Series of daily transaction costs indexed by trade date
        "net_pnl"  : pd.Series of daily net PnL (pnl - costs) indexed by trade date
        "weights"  : pd.DataFrame of daily target weights (trade date x security)
    """
    # -- load data ----------------------------------------------------------
    t0 = time.perf_counter()
    all_data_df = pd.read_parquet(cfg["data_path"]).sort_index()

    # check that has returns
    assert "Return" in set(all_data_df.columns.get_level_values(0)), "Data must include 'Return' variable"


    returns_wide = all_data_df["Return"]
    if returns_wide.isnull().all().any():
        raise ValueError("Some securities have all NaN returns, cannot proceed.")

    securities = sorted(returns_wide.columns)
    N = len(securities)
    dates = returns_wide.index.tolist()
    T = len(dates)

    # -- alpha & cov --------------------------------------------------------
    alpha_df = alpha_fn(all_data_df, cfg)
    cov_dict = risk_model_fn(returns_wide, cfg)

    # -- simulation ---------------------------------------------------------
    capital = cfg["initial_capital"]
    weights = np.zeros(N)
    total_cost = 0.0
    pnl_records = []       # (trade_date, gross_pnl)
    cost_records = []      # (trade_date, cost)
    weight_records = []    # (trade_date, weight_vector)

    start_day = int(max(cfg["cov_lookback_days"], cfg["alpha_lookback_days"]))

    for t_idx in range(start_day, T):
        date = dates[t_idx]

        if date not in cov_dict:
            continue

        alpha_vec = alpha_df.loc[date].values.astype(float)
        if np.isnan(alpha_vec).all():
            continue
        alpha_vec = np.nan_to_num(alpha_vec, nan=0.0)

        Sigma = cov_dict[date]
        target = optimizer_fn(alpha_vec, Sigma, cfg, prev_weights=weights)

        trades = target - weights

        tcost_bps = cfg.get("tcost_bps", 0.0)
        cost = np.sum(np.abs(trades)) * tcost_bps / 10_000 * capital
        total_cost += cost

        weights = target.copy()
        weight_records.append((date, target.copy()))
        cost_records.append((date, cost))

        # Realised PnL from next day's return, attributed to today's
        # trade date.
        if t_idx + 1 < T:
            next_ret = returns_wide.iloc[t_idx + 1].values.astype(float)
            next_ret = np.nan_to_num(next_ret, nan=0.0)
            gross_pnl = np.dot(weights, next_ret) * capital
            pnl_records.append((date, gross_pnl))
            # Drift weights with realised returns. We don't rescale: the optimizer
            # resets weights tomorrow, so any GMV drift only persists one day
            # (~1%) - keep life simple even thought its a small lie
            weights = weights * (1 + next_ret)
            #weights = weights / np.sum(np.abs(weights))

    # -- assemble outputs ---------------------------------------------------
    trade_dates_pnl = [d for d, _ in pnl_records]
    trade_dates_cost = [d for d, _ in cost_records]

    pnl_series = pd.Series(
        [v for _, v in pnl_records],
        index=pd.DatetimeIndex(trade_dates_pnl, name="date"),
        name="pnl",
    )
    cost_series = pd.Series(
        [v for _, v in cost_records],
        index=pd.DatetimeIndex(trade_dates_cost, name="date"),
        name="cost",
    )

    # Align costs to pnl index (last trade date may have no next-day return)
    cost_aligned = cost_series.reindex(pnl_series.index, fill_value=0.0)
    net_pnl_series = pnl_series - cost_aligned

    weights_df = pd.DataFrame(
        [w for _, w in weight_records],
        index=pd.DatetimeIndex([d for d, _ in weight_records], name="date"),
        columns=securities,
    )

    gross_sharpe = 0.0
    if len(pnl_series) > 1 and pnl_series.std() > 0:
        gross_sharpe = float((pnl_series.mean() / pnl_series.std()) * np.sqrt(252))

    net_sharpe = 0.0
    if len(net_pnl_series) > 1 and net_pnl_series.std() > 0:
        net_sharpe = float((net_pnl_series.mean() / net_pnl_series.std()) * np.sqrt(252))

    cumulative = net_pnl_series.cumsum().values
    running_max = np.maximum.accumulate(cumulative)
    max_drawdown = float(np.min(cumulative - running_max)) if len(cumulative) else 0.0

    # Annualized
    metrics = {
        "ann_gross_pnl": round(252 * pnl_series.mean(), 2),
        "ann_cost": round(252 * cost_series.mean(), 2),
        "ann_net_pnl": round(252 * net_pnl_series.mean(), 2),
        "gross_sharpe": round(gross_sharpe, 4),
        "net_sharpe": round(net_sharpe, 4),
        "max_drawdown": round(max_drawdown, 2),
        "avg_hper_days": round(1 / weights_df.diff().abs().sum(axis=1).mean(), 2),
        "avg_leverage": round(weights_df.abs().sum(axis=1).mean(), 2),
    }

    return {
        "metrics": metrics,
        "pnl": pnl_series,
        "costs": cost_series,
        "net_pnl": net_pnl_series,
        "weights": weights_df,
        "elapsed_time": time.perf_counter() - t0,
    }


# ---------------------------------------------------------------------------
# Helpers for saving / plotting (usable in notebooks too)
# ---------------------------------------------------------------------------

def save_outputs(results: dict, cfg: dict) -> None:
    out_dir = Path(cfg.get("output_dir", "."))

    results["weights"].to_csv(out_dir / "daily_weights.csv")

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(results["net_pnl"].index, results["net_pnl"].cumsum().values)
    ax.set_title("Cumulative Net PnL")
    ax.set_xlabel("Trade Date")
    ax.set_ylabel("PnL ($)")
    fig.tight_layout()
    fig.savefig(out_dir / "daily_pnl.png", dpi=150)
    plt.close(fig)

# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the mean-variance backtest.")
    parser.add_argument(
        "config",
        nargs="?",
        default="config.yaml",
        help="Path to config YAML (default: config.yaml)",
    )
    parser.add_argument(
        "--save-outputs",
        action="store_true",
        help="Save outputs to disk"
    )
    args = parser.parse_args()

    cfg = load_config(args.config)
    results = run_backtest(cfg)
    print(json.dumps(results["metrics"]))
    if args.save_outputs:
        save_outputs(results, cfg)
