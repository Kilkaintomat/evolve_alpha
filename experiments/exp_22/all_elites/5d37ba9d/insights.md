# Factor `5d37ba9d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f12b1ff4`; explore=`0ec27c92`; inspirations=`17174cdf`, `ad3e213d`

## Why this mutation
I am introducing a volatility-of-volatility (Parkinson range) component to replace the redundant 252-day high anchor, improving signal diversity as suggested by the latest lineage insights. I am also tightening the smoothing window and introducing rank-based Z-score normalization for the pressure signal to reduce the influence of extreme price shocks and lower the signal turnover.

## Insights used
- strategy_mutation
- turnover_optimization
- signal_mechanics

## Concrete changes from the parent
1. **Replaced redundant long-term momentum (dist_to_high) with a Parkinson-volatility-based regime indicator.** — Existing trend signals were highly correlated; adding a volatility-of-volatility measure (Parkinson range) diversifies the signal source to better capture regime shifts.
2. **Normalized VWAP-close pressure using a rolling Rank-based ZSCORE.** — Standard ZSCORE is sensitive to outliers; using a rank-based normalization bounds the signal influence and prevents extreme price shocks from dominating the cross-sectional rank.
3. **Reduced DECAYLINEAR smoothing window to 5 bars.** — High autocorrelation and turnover indicate the factor is too slow; faster smoothing improves responsiveness to transient alpha and reduces lagging.

