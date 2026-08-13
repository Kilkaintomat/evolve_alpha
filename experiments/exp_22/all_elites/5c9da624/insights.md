# Factor `5c9da624` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e0fff426`; explore=`ba7499e5`; inspirations=`0ce3c517`, `327c0a0e`

## Why this mutation
I am introducing a liquidity-sensitive microstructure factor using turnover-relative momentum to diversify the alpha signals, and increasing smoothing windows (DECAYLINEAR/EMA) to reduce high signal turnover and volatility noise. This hybrid approach preserves robust structural components while addressing the identified bottleneck in signal autocorrelation and consistency.

## Insights used
- [turnover_optimization][beneficial][high]
- [new_mechanism][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing windows for trend and microstructure components (120d/60d) to improve rank stability and reduce turnover.** — High turnover (66.0) currently penalizes fitness. Extending lookbacks to 60-120 days aligns the factor with longer-term structural trends, reducing churn and improving the RankICIR.
2. **Introduced a relative-turnover interaction with residual momentum as an explicit liquidity-risk premium factor.** — Existing factors are nearing saturation. Interacting turnover (volume/mean_volume) with momentum captures the 'liquidity-risk' anomaly, providing a new, uncorrelated alpha source to supplement index-level trends.

