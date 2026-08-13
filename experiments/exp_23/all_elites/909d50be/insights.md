# Factor `909d50be` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a29ef8a`; explore=`59f63c06`; inspirations=`9e3f0d53`, `7a0e14d5`

## Why this mutation
This factor combines the high-recency strengths of Parent 2 (IMAX recency) with a liquidity-validation mechanism inspired by Parent 1, while addressing the high turnover and decay issues noted in the insights. By incorporating volume-relative weighting and smoothing via EMA, we reduce signal churn and stabilize the alpha against microstructure noise.

## Insights used
- [new_mechanism][beneficial][high]
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][high]

## Concrete changes from the parent
1. **Introduced liquidity-conditional breakout signaling by multiplying the IMAX-based recency component by a relative volume factor.** — Validating price breakouts with abnormal trading volume helps filter out low-conviction movements, reducing the noise-driven turnover that hurt the parent's fitness.
2. **Applied EMA smoothing to the final factor output.** — This reduces the day-to-day signal churn, directly addressing the turnover regularizer penalty and stabilizing the ranking for a longer information horizon.

