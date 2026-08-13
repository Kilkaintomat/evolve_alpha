# Factor `bcbe2274` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5b023ca6`; explore=`8dbbbebb`; inspirations=`d72c9034`, `908c3363`

## Why this mutation
To address the high turnover and style overlap identified in the parent, I shifted from a price-only RSI mechanism to a microstructure-based alpha. This implementation integrates Amihud illiquidity and abnormal volume as filters for idiosyncratic momentum, creating a more robust, lower-turnover mechanism that better captures beta-residual alpha.

## Insights used
- mechanism_diversification
- turnover_optimization
- new_mechanism
- performance_gap

## Concrete changes from the parent
1. **Introduced a liquidity-weighted residual momentum factor.** — Replacing simple momentum with an Amihud-liquidity-weighted residual momentum ensures that we capture idiosyncratic alpha while penalizing illiquid/noisy names, directly targeting the performance gap and style correlation issues.
2. **Replaced short-term RSI with a long-memory DECAYLINEAR smoothing.** — High turnover was a critical failure mode; using DECAYLINEAR on a 60-day window forces signal persistence and lowers trading costs, shifting the strategy towards a lower-churn, higher-conviction regime.

