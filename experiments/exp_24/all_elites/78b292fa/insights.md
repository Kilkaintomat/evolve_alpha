# Factor `78b292fa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`628f8741`; explore=`8f4fdf29`; inspirations=`6ec6ba8e`, `ca907563`

## Why this mutation
To improve Recency-weighted RankICIR and reduce turnover, I am introducing an idiosyncratic momentum factor to refine the alpha and tightening the risk-adjustment mechanism. By incorporating a volatility-of-volatility filter and replacing the rigid 60-day window with an adaptive one, we align signal decay with the empirical information horizon.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias][beneficial][high]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Incorporated an idiosyncratic momentum component by residualizing returns against market moves.** — Residualizing returns captures stock-specific skill rather than market beta, addressing the poor b2_net_pnl observed in previous iterations and improving the signal's information quality.
2. **Replaced static rolling windows with adaptive ones based on the information decay horizon.** — Matching the dampener and smoothing windows (40-60 days) to the empirical ic_decay_horizon_raw prevents the inclusion of stale information and reduces signal churn.
3. **Introduced a volatility-of-volatility (vol-of-vol) filter for signal dampening.** — Using the variance of Parkinson volatility penalizes names experiencing regime shifts or structural instability, directly targeting the poor martin_recency metrics.

