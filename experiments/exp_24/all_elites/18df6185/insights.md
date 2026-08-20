# Factor `18df6185` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61c9ee8e`; explore=`0fb9cc0e`; inspirations=`91914eac`, `61dbcde5`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism tied to market performance to capture microstructure anomalies, while simultaneously replacing the heavy DECAYLINEAR(126) with a faster, two-component signal blend to improve the RankIC decay and responsiveness. This hybrid strategy preserves the proven idiosyncratic return extraction while addressing the sluggish signal autocorrelation and poor recency performance observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce a cross-sectional lead-lag factor using LAGGED market returns correlated with current stock returns to capture microstructure anomalies
- [parameter_optimization][rigid][medium]: The 0.972 rank autocorrelation confirms a very slow-moving factor. Balance this by introducing a smaller, faster-decaying component.
- [mechanism_mutation][beneficial][high]: Incorporate a volume-price interplay mechanism like VWAP-close divergence or abnormal volume

## Concrete changes from the parent
1. **Introduced a lead-lag cross-sectional component using REGBETA correlation of past market moves to current returns.** — This captures lead-lag effects where specific stocks over- or under-react to market shifts, adding an informational edge not present in pure residual momentum.
2. **Replaced the single slow-moving DECAYLINEAR(126) with a blend of a fast-decaying microstructure component (VWAP divergence) and a medium-term idiosyncratic trend.** — The previous single-component approach was too slow (autocorr 0.972). Blending a faster signal reduces autocorrelation and improves recency-weighted RankICIR by capturing short-term microstructure alpha.

