# Factor `82ba8f70` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1628c358`; explore=`65233e62`; inspirations=`64e7c772`, `86cd254a`

## Why this mutation
This model abandons price-level momentum in favor of a microstructure-based liquidity anomaly, as suggested by the 'new_mechanism' and 'strategy_mutation' insights. By using the Amihud liquidity ratio (a classic measure of price impact per unit of volume), we target microstructure frictions that are less correlated with existing momentum factors, directly addressing the turnover and style correlation issues identified in the lineage.

## Insights used
- strategy_mutation [harmful] [high]
- new_mechanism [beneficial] [high]
- policy_optimization [beneficial] [high]

## Concrete changes from the parent
1. **Implemented the Amihud illiquidity ratio as a core signal mechanism.** — The Amihud ratio (abs(ret)/value) captures the price impact of trading, which is a structural microstructure anomaly distinct from price momentum. This reduces style correlation and targets information diffusion frictions.
2. **Normalized the signal using a rolling 60-bar EMA to improve signal stability.** — By applying an exponential moving average to the noisy liquidity metric, we reduce daily signal churn and improve the recency-weighted RankICIR, addressing the turnover regularizer penalty.

