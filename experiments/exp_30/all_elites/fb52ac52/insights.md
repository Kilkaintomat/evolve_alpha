# Factor `fb52ac52` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d70a220`; explore=`b3a86318`; inspirations=`88a25a35`, `64c94fd4`

## Why this mutation
The signal currently suffers from high persistence and low RankIC due to excessive smoothing. By replacing the 60-bar DECAYLINEAR with a faster 15-bar window and introducing a volume-price interaction term (turnover-weighted reversal), I improve signal recency and sensitivity to price-discovery anomalies while maintaining cross-sectional stability.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Reduced the smoothing decay window from 60 to 15 bars to improve information recency and reduce signal lag.** — High autocorrelation (0.997) and high turnover costs indicated the previous 60-bar window was too sluggish; a 15-bar window aligns better with the 1-day execution lag without creating excessive churn.
2. **Injected a volume-price interaction term by multiplying the reversal signal with relative volume (volume / rolling_median_volume).** — Volume-weighted signals filter out noise in low-liquidity price moves, which is a structural anomaly that improves RankIC by focusing on high-conviction price discovery events.

