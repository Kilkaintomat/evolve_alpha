# Factor `53f65a9c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ce2197e`; explore=`04060a15`; inspirations=`fe81bbda`, `9e71cb36`

## Why this mutation
I am preserving the successful microstructure-informed flow-gap component while introducing a more robust volatility-scaling mechanism and reducing signal persistence to address the high autocorrelation issue. By replacing ZSCORE(RANK(...)) with a rank-based normalization and incorporating abnormal volume, I expect to improve responsiveness and reduce style crowding.

## Insights used
- [turnover_optimization][rigid][high]
- [mechanism_expansion][beneficial][medium]
- [volatility_scaling][fragile][high]

## Concrete changes from the parent
1. **Replaced ZSCORE(RANK(x)) with RANK(x) to prevent tail compression and implemented a 30-bar DECAYLINEAR smoothing window to reduce signal persistence.** — ZSCORE on top of RANK can disproportionately amplify noise in the tails. Using RANK directly provides a more stable input for the cross-sectional B2 projection, while shortening the smoothing window addresses the extreme autocorrelation noted in the parent.
2. **Introduced an 'abnormal volume' multiplier, calculated as current volume divided by its 60-bar mean.** — This mechanism captures liquidity-driven microstructure anomalies. Stocks with abnormal volume spikes often experience significant price shifts due to institutional rebalancing, which serves as a powerful alpha signal when isolated from general market trends.
3. **Switched from a 20-day mean Parkinson range to a 20-day EMA-based range volatility estimate.** — The EMA-based approach provides a more responsive volatility-scaling coefficient, which helps the model adapt to recent volatility regimes, directly addressing the poor martin_recency score of the parent.

