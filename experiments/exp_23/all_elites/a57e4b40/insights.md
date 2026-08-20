# Factor `a57e4b40` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9115298b`; explore=`a872e1c4`; inspirations=`da5d1f4b`, `b5ca8251`

## Why this mutation
This evolution improves signal responsiveness and reduces turnover by replacing rigid long-window residual momentum with a more dynamic volume-price divergence mechanism and recalibrating the regime modulation. By shifting towards volume-weighted price acceleration, we decrease style correlation with stagnant momentum factors while improving the RankICIR-turnover trade-off.

## Insights used
- [turnover_optimization]
- [alpha_innovation]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced residual momentum with a volume-weighted price acceleration signal (VWAP divergence).** — Residual momentum is a saturated family; by using VWAP-to-close deviation scaled by relative volume, we capture institutional order flow patterns and lower style correlation with canonical trend-following factors.
2. **Increased smoothing window for the final ranking from 10 to 21 days.** — The previous 10-day window led to excessive noise and high turnover; a 21-day window stabilizes the ranking and improves martin_recency by filtering short-term microstructure volatility.
3. **Switched from global ZSCORE to cross-sectional percentile rank for regime gating.** — Global normalization penalizes high-volatility regimes uniformly; percentile ranking ensures that the signal adapts to the relative volatility environment of the current cross-section.

