# Factor `3f29c42f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`f409f5c4`; inspirations=`c0574e5b`, `0e908435`

## Why this mutation
This model blends the GTJA-style price gap mechanics with a liquidity-conditioned VWAP-to-Close ratio to diversify the alpha signal. By incorporating a decay-smoothed overnight gap component and normalizing via cross-sectional ZSCORE, we aim to reduce the high turnover penalty observed in the parent while improving beta-residual alignment.

## Insights used
- strategy_mutation
- mechanism_expansion
- performance_bottleneck
- parameter_optimization

## Concrete changes from the parent
1. **Integrated an intraday liquidity-based signal (Close vs VWAP) to complement price-gap momentum.** — This addresses the performance bottleneck where pure price signals were failing to isolate stock-specific alpha, helping to reduce correlation with broad market beta.
2. **Applied ZSCORE normalization to the cross-sectional factor output.** — This ensures a consistent cross-sectional distribution, improving the factor's stability and RankIC by preventing outliers from dominating the ranking.
3. **Implemented decay-smoothing on the combined signal using DECAYLINEAR.** — This targets the excessive turnover and autocorrelation issues, allowing for a more stable signal that incurs fewer commission costs while maintaining a meaningful horizon.

