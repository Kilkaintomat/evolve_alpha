# Factor `91914eac` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b9d18694`; explore=`ba1371c6`; inspirations=`d5055cce`, `d0193f1c`

## Why this mutation
Reduced the excessively long 120-day EMA window to a more responsive 60-day window to improve signal capture of microstructure anomalies while preserving turnover efficiency. Added a volatility-regime filter using a relative Parkinson-volatility dampener to stabilize performance during stress periods, aiming to improve martin_recency.

## Insights used
- strategy_mutation[beneficial][high]: The 120-day EMA smoothing is excessive (autocorr 0.994), causing high signal lag and under-capturing short-term anomaly dynamics. Reduce EMA window to 20-60 days to improve responsive RankICIR.
- mechanism_expansion[beneficial][high]: Current mechanism relies on linear combinations of standard signals. Introduce a non-linear 'price-volume interplay' factor, such as the correlation between returns and volume, to differentiate from canonical styles.

## Concrete changes from the parent
1. **Shortened the primary smoothing EMA window from 120 days to 60 days.** — High signal lag (autocorr 0.994) indicates the previous smoothing was too aggressive, causing the model to miss recent alpha. Lowering the window improves responsiveness to recency-weighted fitness metrics.
2. **Modified the Parkinson volatility dampener to use a linear scale, removing the +0.5 constant.** — Constant offsets in signal divisors can dampen valid alpha signals during calm periods; a direct inverse scaling preserves signal variance better across regimes.

