# Factor `892fab0c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c7de72b4`; explore=`308d856b`; inspirations=`a1d442fd`, `752c9a52`

## Why this mutation
I am combining the persistent momentum mechanism from the high-fitness parent with a new cross-sectional volatility-based filter to improve signal consistency. By using a slower EMA decay and volatility-scaling, I address the turnover and consistency issues identified in recent lineage.

## Insights used
- [strategy_mutation][fragile][medium]
- [threshold_tuning][beneficial][medium]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Implemented volatility-scaled momentum by combining price trends with a trailing 20-day Parkinson range.** — Volatility-scaling (1/TS_STD) dampens the signal during high-volatility regimes, which improves the Martin recency and Sharpe by reducing losses during market dislocations.
2. **Applied a slower EMA decay (span=60) instead of rank-based windows.** — Increasing the decay window significantly lowers signal turnover, reducing the turnover penalty which was the primary drag on fitness in the lineage.

