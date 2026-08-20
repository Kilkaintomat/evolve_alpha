# Factor `37d1496a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e1cb71b4`; explore=`5674f80f`; inspirations=`82651b54`, `82c635e6`

## Why this mutation
I am combining the microstructure signals from the parent (Corwin-Schultz proxy) with a more robust volatility-of-volatility normalization to address the 'fragile' signal volatility identified in the lineage. By introducing a smoother regime-switching mechanism and reducing signal turnover via longer decay windows, I anticipate a lower regularizer penalty and more stable performance.

## Insights used
- strategy_mutation
- fragile
- parameter_tuning

## Concrete changes from the parent
1. **Introduced a volatility-of-volatility (vol-of-vol) cap to dampen the final signal.** — Raw volatility normalization is prone to explosive behavior during market regimes. Using volatility-of-volatility (the standard deviation of Parkinson range vol) provides a more stable dampener relative to regime shifts.
2. **Increased decay windows for signal smoothing to 252/504 bars.** — Historical lineage shows that higher signal turnover significantly penalizes fitness. Longer decay windows align the signal horizon with the 252-day recency-weighted fitness metric.
3. **Replaced the binary market regime filter with a clipped linear Z-score dampener.** — Binary filters are often too rigid and lead to performance gaps during transition periods. Clipped linear scaling ensures a continuous response to market momentum and volatility.

