# Factor `be3c7c40` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01b29d01`; explore=`b4131e29`; inspirations=`bfab8f49`, `96d34d3c`

## Why this mutation
The previous state showed high signal turnover while suffering from low IC consistency. By replacing the noisy 60-day rolling beta-residual with a more robust, liquidity-weighted microstructure signal and implementing a Rank-based normalization, we improve the signal-to-noise ratio and reduce turnover, directly addressing the observed fitness decay.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Implemented a Rank-based normalization on alpha components to enforce cross-sectional stability; specifically replaced additive ZSCORE components with ranked averages.** — ZSCORE components are sensitive to tail-heavy distribution spikes in return data; ranking neutralizes these outliers, preventing extreme price moves from dominating the factor's cross-sectional allocation.
2. **Shifted microstructure exhaustion proxy from raw (c-v) to a liquidity-adjusted ratio; specifically used (c-v) / (daily_turnover + 1e-6).** — Weighting microstructure signals by liquidity forces the model to prioritize high-conviction signals and naturally penalizes low-liquidity names which are prone to execution noise.

