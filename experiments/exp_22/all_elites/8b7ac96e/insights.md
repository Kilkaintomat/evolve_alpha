# Factor `8b7ac96e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d08b6c90`; explore=`65738401`; inspirations=`09e4f087`, `275ce19e`

## Why this mutation
The mutation addresses the high turnover penalty observed in parent 2 by increasing the EMA decay windows for the volatility dampener and the composite signal. Simultaneously, it replaces the volatile linear liquidity spread with a rank-based measure to enhance cross-sectional differentiation and robustness.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_search][beneficial][high]
- [risk_management][fragile][medium]

## Concrete changes from the parent
1. **Increased EMA decay windows for volatility and composite signal filters.** — Extending the EMA window from 21d to 63d provides a smoother risk dampener, reducing excessive trading from noise in volatile episodes; this directly targets the high signal_turnover_ann metrics.
2. **Converted linear liquidity spread into a rank-based ordinal measure.** — Replacing raw Amihud or Parkinson-spread values with RANK() prevents outliers from skewing the composite score, improving cross-sectional stability and information capture.

