# Factor `1701fb9a` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f39c5d53`; explore=`9c92034e`; inspirations=`5442f4cd`, `123b7703`

## Why this mutation
The parent strategy is highly performant but suffers from excessive turnover and high autocorrelation, leading to an unnecessary fitness penalty. This mutation increases the final smoothing window to reduce churn and applies a cross-sectional ZSCORE to the gap_alpha term to stabilize the signal against outliers, directly addressing the turnover and martin_recency issues.

## Insights used
- turnover_optimization
- mechanism_tuning
- martin_improvement

## Concrete changes from the parent
1. **Increased the final EMA smoothing window from 3 to 12 bars to reduce signal churn.** — High turnover and autocorrelation (0.825) penalize fitness; increasing the smoothing window acts as a low-pass filter to dampen high-frequency noise, improving the rank-consistency of the signal.
2. **Applied ZSCORE normalization to the gap_alpha signal component before integration.** — Gap alpha can produce extreme outliers during market gaps. ZSCORE-normalization ensures the contribution of this component is relative and balanced with other signal parts, improving historical consistency (martin_recency).

