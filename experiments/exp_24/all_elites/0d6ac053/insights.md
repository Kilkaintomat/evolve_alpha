# Factor `0d6ac053` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9058fe78`; explore=`d491f6d2`; inspirations=`86b98205`, `bfecef06`

## Why this mutation
The current signal suffers from high turnover and reliance on simple momentum. By introducing a 'trend quality' filter using RSQUARE_T and smoothing the volatility dampener through dynamic percentile gating, we can improve signal robustness and reduce turnover friction, aligning with the observed fitness improvements in the lineage.

## Insights used
- The 90-bar EMA smoothing is too slow for short-term alpha, causing high lag (decay horizon 40.0). Reduce smoothing window to stabilize turnover without sacrificing sensitivity to recent regime shifts.
- The vol-dampener (1/(1+exp(ZSCORE))) is a static sigmoid. Replace with a dynamic volatility-regime switch that gates the signal based on the Parkinson range relative to its 252-day historical percentiles.
- High signal turnover (34.8) suggests the underlying momentum component is jittery. Incorporate a 'trend quality' filter using RSQUARE_T(ret, days=60) to only trade stocks with consistent, non-random price paths.

## Concrete changes from the parent
1. **Implemented a trend quality filter using RSQUARE_T(ret, 60) to suppress noisy momentum signals.** — High turnover is driven by jittery momentum entries; filtering by R-squared ensures we only trade stocks with consistent, non-random price paths, which improves signal stability.
2. **Replaced static sigmoid vol-dampener with a dynamic volatility regime switch based on 252-day historical Parkinson range percentiles.** — Static dampeners often fail during regime shifts; dynamic gating based on rolling percentiles ensures the signal is suppressed only when relative volatility is historically extreme.
3. **Reduced EMA smoothing window to 60 bars to reduce signal lag.** — The 90-bar window caused excessive lag. A 60-bar window better balances the trade-off between signaling responsiveness and turnover reduction.

