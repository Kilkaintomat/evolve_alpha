# Factor `16849486` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e8386fe8`; explore=`8686e5da`; inspirations=`81ec65e2`, `b56c414b`

## Why this mutation
Replaced the brittle, high-turnover additive ZSCORE logic with a robust, non-linear cross-sectional ranking mechanism based on relative intraday gap performance. This shift addresses the 'style_convergence' and 'fitness_bottleneck' by creating a mechanism focused on high-frequency microstructure anomalies rather than saturated return-residual styles.

## Insights used
- style_convergence
- turnover_optimization
- mechanism_redevelopment

## Concrete changes from the parent
1. **Implemented a sector-aware relative intraday gap signal to replace global ZSCORE additive components.** — Global ZSCOREs often wash out relative strength; calculating the gap performance relative to past windows and sector-level liquidity preserves alpha while reducing reliance on saturated residual return models.
2. **Introduced a non-linear volatility scaling using Parkinson-based range normalization for the gap signals.** — Standardized normalization creates extreme outliers. Scaling by Parkinson range ensures that signals are weighted by their conviction relative to intraday volatility, which helps reduce turnover and improve signal consistency.

