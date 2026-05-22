"""
Risk models (covariance estimation).

Each function must have the signature:
    fn(returns_wide: pd.DataFrame, cfg: dict) -> dict[datetime, np.ndarray]

Returns a dict mapping date -> (N x N) covariance matrix, where N matches
the column order of returns_wide. Only dates with sufficient history are
included. Values must be positive semi-definite.
"""

import numpy as np
import pandas as pd


def compute_rolling_cov(returns_wide: pd.DataFrame, cfg: dict) -> dict:
    window = int(cfg["cov_lookback_days"])
    ridge = float(cfg.get("cov_ridge", 1e-6))
    shrink = float(cfg.get("cov_shrink", 0.2))
    dates = returns_wide.index
    vals = returns_wide.values
    T, N = vals.shape
    cov_dict = {}

    for t in range(window, T):
        block = vals[t - window:t]
        cov = np.cov(block, rowvar=False, bias=False)
        diag = np.diag(np.diag(cov))
        cov = (1 - shrink) * cov + shrink * diag
        cov += np.eye(N) * ridge
        cov_dict[dates[t]] = cov
    return cov_dict
