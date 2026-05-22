import numpy as np
import cvxpy as cp


def optimize_weights(
    alpha: np.ndarray,
    Sigma: np.ndarray,
    cfg: dict,
    prev_weights: np.ndarray | None = None,
) -> np.ndarray:
    """
    Solve for portfolio weights that maximize risk-adjusted alpha subject to
    exposure and position constraints.

    Maximizes `alpha @ w - risk_aversion * w' Sigma w` subject to:
      - per-asset position cap: |w_i| <= max_position_weight
      - gross exposure cap:     ||w||_1 <= max_gross_exposure
      - budget constraint:      sum(w) == 0 (dollar-neutral) or
                                sum(w) == 1 with w >= 0 (long-only)

    Params:
        alpha: Expected returns, shape (N,).
        Sigma: Covariance matrix of asset returns, shape (N, N). Wrapped in
            `cp.psd_wrap` to tolerate small numerical asymmetry.
        cfg: dict with keys "risk_aversion", "max_position_weight",
            "max_gross_exposure", and "budget_constraint" (one of
            "dollar_neutral" or "long_only").
        prev_weights: Previous period's weights, shape (N,). Currently unused;
            available for turnover-penalty extensions.

    Returns:
        Optimal weights, shape (N,). Returns zeros if the solver fails to find
        a feasible solution.
    """    
    N = len(alpha)
    w = cp.Variable(N)

    objective = cp.Maximize(
        alpha @ w - cfg["risk_aversion"] * cp.quad_form(w, cp.psd_wrap(Sigma))
    )
    constraints = [
        cp.abs(w) <= cfg["max_position_weight"],
        cp.norm(w, 1) <= cfg["max_gross_exposure"],
    ]
    if cfg["budget_constraint"] == "dollar_neutral":
        constraints.append(cp.sum(w) == 0)
    else:
        constraints.append(cp.sum(w) == 1)
        constraints.append(w >= 0)

    prob = cp.Problem(objective, constraints)
    prob.solve(solver=cp.CLARABEL)

    if w.value is None:
        return np.zeros(N)
    return np.array(w.value).flatten()