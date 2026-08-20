# Factor `14f190f5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`7ddf0ac5`; explore=`d1eae559`; inspirations=`975c4f25`, `6423a9ce`

## Why this mutation
The existing factor was crippled by excessive weight on simple price-volume correlations and a poorly tuned autocorrelation. By integrating a multi-component microstructure signal based on Amihud illiquidity and volume-weighted gaps, then normalizing via rank-based transformations, I am targeting a more robust, low-churn alpha that avoids the regime-specific noise of previous iterations.

## Insights used
- strategy_mutation
- turnover_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced static macro and volume primitives with a composite rank-based microstructure signal (Amihud and volume-weighted gap).** — Moving from raw ratio scaling to rank-based components mitigates the impact of extreme outliers and prevents specific features like price-VWAP divergence from dominating the signal. This structural pivot allows for more stable cross-sectional ordering.
2. **Adjusted the DECAYLINEAR smoothing window to 30 bars and introduced a liquidity-gated volume filter.** — A 90-bar window induced excessive lag, contributing to the poor autocorrelation (0.995). Shortening the window to 30 bars allows for faster adaptation to microstructure frictions while maintaining sufficient stability to keep turnover within acceptable bounds.

