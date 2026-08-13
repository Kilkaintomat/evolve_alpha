# Factor `19b26c59` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`aaa4e0bd`; inspirations=`d491f6d2`, `2286e69f`

## Why this mutation
Acting on the beneficial turnover optimization and path quality insights, I increased smoothing windows to reduce signal turnover and replaced the volatile ZSCORE component weights with robust RANK-based blending. This approach balances structural signal persistence with cross-sectional stability to improve the recency-weighted fitness.

## Insights used
- turnover_optimization
- path_quality
- strategy_mutation

## Concrete changes from the parent
1. **Increased signal smoothing horizons and transitioned from EMA to recursive DECAYLINEAR windows.** — Extending the smoothing windows to 120/240 bars reduces signal noise and rank churn, directly addressing the high turnover observed in the parent while improving the signal persistence required for long-only book participation.
2. **Replaced ZSCORE-based signal synthesis with RANK-based blending.** — ZSCORE is sensitive to outliers and cross-sectional distribution shifts; RANK-based blending ensures that each component contributes uniformly to the final signal, enhancing robustness against extreme market moves.

