# Factor `e64dbcc5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61c9ee8e`; explore=`61dbcde5`; inspirations=`91914eac`, `74b0fa56`

## Why this mutation
The refined strategy addresses excessive turnover inertia by shifting from a rigid 126-bar EMA to a faster-decaying 60-bar EMA, while simultaneously normalizing liquidity signals with relative turnover to improve cross-regime robustness. These refinements specifically target the high-turnover regularizer drag and the slow signal responsiveness identified in the parent metrics.

## Insights used
- strategy_mutation
- threshold_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Transitioned from 126-bar EMA to 60-bar EMA to improve signal responsiveness and recency-weighted capture.** — The previous 126-bar window was overly inertial, failing to adapt to rapid regime changes; a 60-bar window provides a better balance between signal stability and recency sensitivity.
2. **Normalized Amihud liquidity signal using relative turnover (current / median) instead of raw volume.** — Raw volume is biased by scale; normalizing by rolling median turnover creates a stationary and more comparable liquidity metric across different market capitalization tiers.
3. **Expanded the volatility dampener range to a more flexible sigmoid-based scaling.** — The hard [0, 2] clip on Parkinson volatility was too rigid; a sigmoid transformation allows for smoother and more continuous dampening of alpha in high-volatility regimes.

