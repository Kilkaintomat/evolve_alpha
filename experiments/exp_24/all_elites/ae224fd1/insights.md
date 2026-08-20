# Factor `ae224fd1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`54000799`; explore=`5eec61a9`; inspirations=`cad0125d`, `86cd254a`

## Why this mutation
The current alpha signal suffers from over-smoothed, noisy microstructure inputs that lack predictive power. This mutation replaces the stagnant multi-layer smoothing and poorly calibrated macro trends with a responsive, gap-based idiosyncratic alpha mechanism, incorporating a faster decay profile and volatility-adjusted scaling to recover predictive signal strength.

## Insights used
- The market regime filter (tanh factor) is currently too sharp (multiplier 50). This likely forces binary regimes that increase turnover. Lower the multiplier to 10-20 to achieve smoother, more stable signal transitions.
- Turnover is 14.0, exceeding the target of 10.0. While DECAYLINEAR(80) is used, increase the lookback window to 120-150 bars to further reduce turnover and improve the turnover regularizer impact.
- Introduce an intra-day gap measure (open/close ratio) to capture overnight risk premia, as current micro-structure components (Parkinson range) are dominated by noise.

## Concrete changes from the parent
1. **Replaced the overly sensitive tanh(50*) regime filter with a more gradual tanh(15*) to prevent binary regime flipping.** — High tanh multipliers cause sudden, sharp shifts in signal weighting during noisy market periods; lowering the transition sensitivity improves signal stability.
2. **Introduced an overnight gap factor (log(open/shifted_close)) and replaced the 60-day beta with a 120-day estimation window.** — Overnight gaps provide distinct information from intraday microstructure; updating the beta window to 120 days balances sensitivity to recent regime changes with estimation robustness.
3. **Adjusted the smoothing window from 80 bars to 140 bars using DECAYLINEAR to lower turnover.** — The target turnover is 10.0; extending the decay horizon reduces unnecessary churn while keeping the signal responsive enough to maintain information decay horizons.

