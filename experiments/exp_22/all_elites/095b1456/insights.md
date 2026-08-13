# Factor `095b1456` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`26662550`; explore=`fa22de3e`; inspirations=`d6dca84c`, `c021bc42`

## Why this mutation
Combining microstructure-based abnormal turnover with a dynamic gap-weighted price position signal addresses the high signal turnover and poor residual alpha extraction identified in the lineage. By shortening the lookback windows to 7 days, we capture more transient microstructure anomalies while using DECAYLINEAR to maintain stability and control the regularizer penalty.

## Insights used
- strategy_mutation
- threshold_tuning
- turnover_regularization

## Concrete changes from the parent
1. **Introduced a dynamic, gap-weighted price-position signal combined with abnormal volume using a shorter 7-day lookback window.** — Shortening the window helps capture transient microstructure alpha, while the gap-weighting provides a source of residual return that is independent of simple price momentum.
2. **Applied DECAYLINEAR(10) to the final cross-sectional rank of the signal.** — This smoothing mechanism stabilizes the ranking across days, reducing turnover-related costs without sacrificing the predictive power of the underlying signal structure.

