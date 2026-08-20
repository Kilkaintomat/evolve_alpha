# Factor `6bef8f6e` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`6c99b1f0`; explore=`567fe592`; inspirations=`956b1c33`, `047dc1da`

## Why this mutation
This mutation stabilizes the signal by replacing the overly aggressive SIGNEDPOWER volatility penalty with a rank-based volatility adjustment and extends the decay windows to harmonize with the observed 0.886 autocorrelation. By pivoting to return-based components, we ensure stationarity while addressing the poor Martin ratio and high turnover identified in lineage metrics.

## Insights used
- High signal turnover (48.4) compared to the 0.944 autocorrelation suggests excessive sensitivity to intraday noise. Replace the raw-signal summation with a DECAYLINEAR to smooth the entry/exit points.
- The factor relies on raw prices; these often contain structural drift. Use daily returns (ret) for all components instead of raw levels to ensure stationarity across different price scales.
- The SIGNEDPOWER(std_adj, 1.5) scaling is aggressive. The poor Martin ratio (-3.785) indicates drawdowns are not well-managed; consider replacing SIGNEDPOWER with a rank-based volatility adjustment to dampen tail impact.

## Concrete changes from the parent
1. **Transitioned from raw price levels to daily return-based components and increased signal decay windows from 120/240 to 240/480.** — Using returns ensures stationarity and prevents structural drift found in raw prices. Longer decay windows (240/480) reduce signal noise and turnover, directly targeting the high turnover_reg penalty.
2. **Replaced non-linear SIGNEDPOWER volatility adjustment with a rank-based volatility normalization using a 60-day rolling standard deviation.** — Non-linear scaling was too aggressive, causing drawdowns. A rank-based approach is more robust to cross-sectional outliers and improves the Martin ratio by tempering extreme volatility responses.

