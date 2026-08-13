# Factor `4cc0a6c5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9ac28948`; explore=`f39c5d53`; inspirations=`5442f4cd`, `af30c20e`

## Why this mutation
The model currently suffers from excessive turnover (112.1) which penalizes fitness. I have introduced a ZSCORE-based cross-sectional normalization for the gap alpha to stabilize signal inputs and increased the final EMA smoothing from 3 to 10 to reduce churn and improve persistence as suggested by autocorrelation metrics.

## Insights used
- turnover_optimization
- mechanism_tuning

## Concrete changes from the parent
1. **Normalized gap_alpha and other additive signal components using ZSCORE before combination to ensure uniform cross-sectional impact.** — Prevents signals with different absolute magnitudes from dominating the combined factor, reducing noise and improving cross-sectional distribution.
2. **Increased the final EMA window from 3 to 10 bars to reduce signal turnover and enhance persistence.** — High turnover was identified as a primary fitness drag; smoother signals reduce daily trading costs and align better with the autocorrelation requirements.

