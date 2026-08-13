# Factor `d004d166` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b9d18694`; explore=`8f00e908`; inspirations=`2cc9ca8e`, `55cb871a`

## Why this mutation
The current factor suffers from extreme persistence (autocorr 0.999) and weak Martin recency due to rigid EMA smoothing. We introduce a multi-scale beta estimation and a more responsive, volume-sensitive residual signal to capture regime shifts, while lowering the smoothing window to improve responsiveness.

## Insights used
- The current factor uses excessive smoothing (60-day EMA) causing high rank autocorrelation (0.999). Mutation should reduce the EMA window to increase sensitivity to recent regime shifts while monitoring turnover.
- Introduce a multi-scale beta estimation (e.g., 20-day vs 120-day) to capture both short-term tactical and long-term structural market sensitivity changes.
- Test shorter windows (10-20) to improve the ic_decay_horizon, as the current 40-bar horizon may be too slow for modern MOEX regime changes.

## Concrete changes from the parent
1. **Implemented a multi-scale beta estimation to capture structural sensitivity, replacing single-window REGBETA.** — Using both 20-day (tactical) and 120-day (structural) beta decay-weighted averages provides a more robust market-neutral residual, better adapting to changing volatility regimes.
2. **Reduced smoothing window from 60-day EMA to 25-day EMA and added a 15-day DECAYLINEAR component.** — The previous 60-day EMA was too rigid, leading to near-perfect autocorrelation; faster decay filters improve sensitivity to new regime information while keeping turnover manageable.

