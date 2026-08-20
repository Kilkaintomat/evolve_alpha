# Factor `40e667ca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5ab777b`; explore=`63bde5f8`; inspirations=`36fa4cd4`, `18df6185`

## Why this mutation
This evolution synthesizes high-fitness structural components from the secondary parent with targeted robustness improvements. By replacing the binary regime mask with a continuous Z-scored trend-strength indicator and incorporating Parkinson-volatility normalization, we enhance signal stability and coverage while minimizing turnover penalty.

## Insights used
- regime_filter_bias
- path_quality_optimization
- turnover_reduction

## Concrete changes from the parent
1. **Replaced binary regime mask with a continuous, cross-sectionally normalized regime-strength signal.** — Binary masks cause coverage gaps and signal discontinuity. Using a continuous regime weight (Z-scored) allows for smoother entry/exit and better utilization of information during moderate market regimes.
2. **Standardized Parkinson volatility using ZSCORE before applying it to trend-consistency measures.** — Parkinson volatility is scale-sensitive. Z-scoring ensures that the volatility filter acts uniformly across the cross-section, reducing the impact of high-volatility outliers on our trend-quality metric.
3. **Extended decay windows to 360 days for core signal components.** — Extending the decay length directly addresses the turnover penalty by forcing lower churn, aligning with the target <10x signal turnover and improving long-term signal consistency.

