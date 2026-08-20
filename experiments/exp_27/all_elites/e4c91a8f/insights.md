# Factor `e4c91a8f` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`309389b7`; explore=`15127cf0`; inspirations=`6f4c00a1`, `4374ade1`

## Why this mutation
I have replaced the high-turnover, binary ranking logic with a continuous, liquidity-adjusted volume-flow mechanism. By utilizing cumulative turnover ratio shifts normalized by Parkinson volatility, the factor targets persistent microstructure anomalies while drastically reducing churn to stabilize the beta-neutral book.

## Insights used
- turnover_optimization
- horizon_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Replaced short-term binary ranking with a continuous cross-sectional ZSCORE factor based on volume-flow and Parkinson volatility.** — High turnover (144.4) was penalized heavily; switching to a continuous signal smoothed by DECAYLINEAR (30-day window) reduces churn while better capturing the persistent microstructure flow anomaly.
2. **Integrated Parkinson range volatility into the signal normalization.** — Replacing simple standard deviation with Parkinson volatility (high/low) provides a more robust indicator of intraday range, improving the signal-to-noise ratio in the beta-neutral book.

