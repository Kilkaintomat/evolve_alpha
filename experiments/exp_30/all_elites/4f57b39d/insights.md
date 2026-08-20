# Factor `4f57b39d` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`c0574e5b`; explore=`82579af3`; inspirations=`f409f5c4`, `769bd7b3`

## Why this mutation
I synthesized a liquidity-conditioned microstructure mechanism by combining overnight gap dynamics with intraday VWAP-price deviations, replacing pure price volatility with a residualized liquidity factor to reduce style crowding and beta-dependency. This hybrid approach addresses the negative beta-neutral performance of the parent by explicitly removing market exposure via beta-residualization and using continuous ranking metrics instead of binary conditions.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_change [neutral] [high]
- mechanism_expansion [beneficial] [high]

## Concrete changes from the parent
1. **Implemented beta-residualized price momentum by subtracting the rolling beta-weighted market return from individual stock returns.** — This addresses the negative beta-neutral performance observed in the parents, ensuring the factor captures stock-specific alpha rather than broad market beta.
2. **Integrated an overnight gap feature (open vs previous close) and VWAP-close deviation to capture intraday microstructure reversals.** — This diversifies the signal mechanism beyond simple price momentum, helping to lower style correlation and reduce factor churn by focusing on microstructure anomalies.
3. **Replaced binary conditional logic with continuous normalized metrics using ZSCORE for cross-sectional stability.** — Continuous metrics improve the RankIC stability and provide a more informative signal than binary indicators which are susceptible to noise at threshold boundaries.

