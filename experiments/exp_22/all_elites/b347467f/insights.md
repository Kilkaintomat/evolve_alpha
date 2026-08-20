# Factor `b347467f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`add72ed2`; explore=`d824a586`; inspirations=`2d829e38`, `9e17db4e`

## Why this mutation
The current signal suffers from high turnover and inconsistent performance (Martin ratio). By increasing the smoothing window and introducing an Amihud-based liquidity filter, we reduce churn and refine the alpha to focus on higher quality, less noisy price-volume interactions.

## Insights used
- [turnover_optimization]
- [new_mechanism]
- [policy_bias_optimization]

## Concrete changes from the parent
1. **Increased the primary smoothing window from 4 to 20 bars and implemented a liquidity-based signal dampener using Amihud's measure.** — Increasing the EMA smoothing window reduces noise-driven trading, addressing the high signal_turnover_ann. The Amihud liquidity filter ensures that signals are weighted by market impact, which improves rank autocorrelation and stabilizes performance across regime shifts.

