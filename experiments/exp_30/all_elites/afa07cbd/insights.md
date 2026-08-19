# Factor `afa07cbd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d70a220`; explore=`b3a86318`; inspirations=`88a25a35`, `64c94fd4`

## Why this mutation
This mutation targets the low RankIC and high autocorrelation issues by replacing the sluggish 60-bar TS_MIN with a more responsive 10-bar price-volume interaction, and incorporates an overnight gap component to improve signal diversity. By shifting from a static volatility normalization to a rolling rank-based liquidity filter, we reduce sensitivity to outliers while maintaining the structural integrity of the reversal mechanism.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced slow 60-bar lookbacks with 10-bar price-volume interactions and added an overnight gap component to the reversal signal.** — High autocorrelation and low RankIC indicated that the signal was too slow to capture meaningful reversal; shortening the lookback window improves responsiveness while the gap component adds a distinct, non-correlated alpha driver.
2. **Replaced Parkinson volatility normalization with a rolling cross-sectional rank-based filter for volume-weighted liquidity.** — Static rolling mean normalization for volatility was too rigid; switching to a cross-sectional rank-based filter prevents outlier price spikes from dominating the ranking and improves robustness against regime shifts.

