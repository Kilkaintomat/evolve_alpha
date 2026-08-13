# Factor `abbf3d34` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1e725c2a`; explore=`3dbbf856`; inspirations=`1b347e06`, `9183ca09`

## Why this mutation
I am introducing a regime-aware volatility filter to modulate the price-pressure signal, addressing the lack of predictive edge identified in the insights. I am also increasing the smoothing window to lower the turnover regularizer drag, which has been consistently harmful to fitness.

## Insights used
- The signal_turnover_ann is too high (71.4) relative to the 10x target, causing significant turnover regularizer drag. Increase the EMA window beyond 20 bars to lower churn.
- The factor relies on raw brent trends across all stocks; this lacks cross-sectional diversity. Introduce interaction terms with sector identifiers or stock-specific beta to differentiate the response.

## Concrete changes from the parent
1. **Increased signal smoothing window from 20 to 60-day EMA and replaced raw brent trend with a cross-sectionally ranked stock-specific beta interaction.** — Increasing the EMA window directly targets the high turnover penalty by slowing signal churn. Using stock-specific beta interaction instead of a global Brent trend adds essential cross-sectional differentiation, addressing the lack of diversity observed in raw macro factors.

