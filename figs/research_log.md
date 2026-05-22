# Research Log

## 2026-05-04 — branch: researcher/may04-4

**Best result:** net_sharpe=0.165 | risk_aversion=20, tcost_penalty=0.001, overnight_blend=0.1, alpha_lookback_days=10 (mean reversion)

### What worked and why
- **Turnover penalty (exp3):** Adding tcost_penalty=0.001 to the optimizer objective cut costs from $84k to $56k/yr, turning net_pnl positive for the first time (net_sharpe 0.0→0.10).
- **Higher risk_aversion=20 (exp4):** More aggressive shrinkage of positions improved portfolio construction, pushing net_sharpe from 0.10 to 0.15.
- **Overnight gap blend=0.1 (exp7):** Blending 10% overnight return reversal reduced costs slightly ($53k) while adding orthogonal signal, net_sharpe 0.154→0.165.

### What didn't work and why
- **Longer alpha_lookback_days (exp2):** Longer windows flipped the signal back to momentum (negative Sharpe); mean reversion is purely short-term.
- **EWMA covariance (exp5):** Faster-adapting risk model hurt portfolio quality, presumably because faster adaptation leads to noisier estimates.
- **Volume blend (exp6):** Volume-weighted signal increased turnover sharply without improving gross alpha.
- **Single-day reversal blend (exp9):** Very noisy; caused near-daily position flipping, exploding costs to $200k+/yr.
- **Vol normalization (exp10):** Z-score normalization improved gross_sharpe to 0.9 but increased turnover so much that net Sharpe fell to 0.10.

### What to try next (ordered by expected impact)
1. Tune `overnight_blend` finely around 0.05–0.15 with risk_aversion also swept jointly
2. Try intraday momentum: (Close-Open)/Open as signal, fade intraday moves
3. Use `cov_lookback_days` sweep — shorter (60-90 days) might improve responsiveness without EWMA noise
4. Tune `cov_shrink` — the current 0.2 diagonal shrinkage was never swept
5. Try a longer-term momentum blend (60-day) on top of short-term mean reversion (decorrelated signals)

### Structural insights
- **Turnover is the binding constraint:** Gross alpha is plentiful (0.58 gross Sharpe achievable), but at 1.5-day average holding periods, costs ($84k) match or exceed gross PnL ($82k). Any alpha modification that increases turnover is immediately uneconomic.
- **Mean reversion is the regime here:** All momentum signals (short and long term) hurt. The 10-day window is the sweet spot — shorter raises turnover, longer flips to momentum.
- **Vol-normalizing the signal increases turnover** because the normalized signal oscillates more rapidly across assets, even though it looks better in Sharpe terms before costs.

---

## 2026-05-04 — branch: researcher/may04-5

**Best result:** net_sharpe=0.862 | risk_aversion=13, tcost_penalty=0.0005, overnight_blend=0.3, momentum_blend=0.6, momentum_lookback=120, cov_lookback=90, cov_shrink=0.0

### What worked and why
- **cov_lookback_days=90 (exp12):** Shorter covariance window (vs 120) improved risk model responsiveness, net_sharpe 0.165→0.298.
- **cov_shrink=0.0 (exp13):** Removing diagonal shrinkage let the 90-day cov matrix work without bias, net_sharpe 0.298→0.321.
- **Long-term momentum blend (exp15):** Adding 60% 120-day momentum to 40% short-term mean-rev was the biggest single jump; lower turnover ($31k costs) with higher gross PnL, net_sharpe 0.321→0.757.
- **risk_aversion=13 (exp16):** Lower risk aversion with the stronger momentum signal allowed more aggressive positioning, net_sharpe 0.757→0.811.
- **tcost_penalty=0.0005 (exp17):** Slightly lower turnover penalty balanced holding period vs cost reduction, net_sharpe 0.811→0.820.
- **overnight_blend=0.3 (exp18):** Higher overnight gap weight complemented the 3-way signal structure, net_sharpe 0.820→0.862.

### What didn't work and why
- **Intraday reversal blend (exp14):** Fading (Close-Open)/Open moved in the wrong direction — adding this signal hurt alpha quality.
- **alpha_lookback_days re-sweep (exp19):** 10 days still optimal; mean-reversion window hasn't changed despite new signal composition.
- **cov_ridge sweep (exp20):** No meaningful difference from 1e-8 to 1e-6; numerical regularizer is not the binding constraint.
- **momentum_blend re-sweep (exp21):** 0.6 remains optimal after overnight_blend change; the blend structure is stable.

### What to try next (ordered by expected impact)
1. Try OHLC-based alpha variants: High-Low range normalized reversal (captures volatility regime)
2. Jointly sweep momentum_blend and tcost_penalty — there's an unexplored interaction
3. Add a second momentum signal with shorter lookback (20-40 days) as a third blend component
4. Test cov_lookback 75-85 (finer grid around 90) — might squeeze more from the risk model
5. Try increasing max_position_weight (currently 0.1) — might allow more concentrated bets on strong signals

### Structural insights
- **Long-term momentum is strongly positive** in this dataset — the previous session found only short-term mean reversion, but the 120-day window was the breakthrough.
- **The alpha regime flipped:** Previous session found "only mean reversion works"; this session found 60% long-term momentum + 40% reversal is the winning combination. The key was the 120-day (not 60-day) lookback — shorter momentum windows converge to mean reversion.
- **Risk aversion and momentum interact:** Higher momentum weight allows lower risk_aversion (13 vs 20) because the momentum signal is more persistent and requires less shrinkage.
- **Costs collapsed from $53k to $41k** as holding period extended from 1.5 days to 3 days — the momentum signal's slower dynamics are inherently lower-turnover.
