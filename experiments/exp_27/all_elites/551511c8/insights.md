# Factor `551511c8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fe81bbda`; explore=`9e71cb36`; inspirations=`04060a15`, `6ce2197e`

## Why this mutation
I am introducing a macro-conditioned regime gate using USDRUB trends and replacing the brittle Parkinson-style volatility with a more robust rolling range-based normalization. This strategy addresses the high style correlation and turnover issues identified, aiming to preserve the beneficial microstructure signal while diversifying the alpha source.

## Insights used
- turnover_regularization
- mechanism_design
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a macro-regime gate by multiplying the signal by the sign of the 60-day USDRUB trend.** — This reduces style crowding (momentum correlation) by conditioning the signal on exogenous FX regimes, allowing the factor to flip its bias based on broader market liquidity conditions.
2. **Introduced an adaptive volume-shock component by replacing 20-day mean turnover with a 10-day EMA.** — Using a shorter, adaptive window for volume normalization better captures ephemeral abnormal volume shocks, which are more predictive of short-term price pressure than static 20-day averages.
3. **Added rank-based smoothing by clipping the signal based on cross-sectional rank change magnitude.** — This acts as a turnover regularizer by only permitting updates when the ranking shift is significant, effectively reducing transaction costs without sacrificing the core information signal.

