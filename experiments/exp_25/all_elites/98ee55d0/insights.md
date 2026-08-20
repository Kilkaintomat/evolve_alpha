# Factor `98ee55d0` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2f52a0ce`; explore=`2e8bf5cc`; inspirations=`a98cc252`, `62a17803`

## Why this mutation
The prior factor suffered from high style correlation with known momentum strategies and excessive signal staleness (autocorr 0.999). I am refactoring the mechanism to prioritize a lead-lag microstructure component, introducing return residuals to decouple from market beta, and balancing the overnight/intraday signals using Z-score standardization to reduce style crowding.

## Insights used
- style_diversification
- signal_smoothing
- mechanism_design
- factor_logic

## Concrete changes from the parent
1. **Integrated cross-sectional lead-lag signals using 20-day returns residuals against lagged market returns.** — Residualizing returns against lagged market moves captures inefficiency in how information propagates across liquid stocks, reducing reliance on simple momentum and diversifying the alpha source.
2. **Standardized components (overnight/intraday/microstructure) before summation using ZSCORE.** — Standardization prevents high-magnitude components from dominating, ensuring each alpha source contributes to the final ranking, which is crucial for reducing style-max-corr.
3. **Reduced smoothing window from 60 to 30 days and optimized decay.** — A 60-day window was creating excessive signal staleness. Shortening the window while maintaining the DECAYLINEAR operator improves responsiveness to microstructure frictions while keeping turnover within reasonable limits.

