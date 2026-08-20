# Factor `5cfcdc7e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d7b8784c`; explore=`c09ca2de`; inspirations=`d8871087`, `e80729ee`

## Why this mutation
The parent program suffers from high turnover and poor Martin ratio due to its sensitivity and linear persistence. By introducing a gap-based component and a non-linear volatility scaling (Parkinson range), we add orthogonal information while stabilizing the ranking against noise.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated an overnight-gap component (Open/Close leg) to capture price discovery patterns.** — Overnight information is often distinct from intraday momentum; incorporating this gap signal reduces style correlation with simple momentum factors.
2. **Replaced simple 20-bar volatility with the Parkinson range estimator for non-linear scale adjustment.** — The Parkinson range is more sensitive to intraday price extremes than simple close-to-close standard deviation, leading to better risk-adjusted signal weighting.
3. **Increased EMA decay-smoothing window from 20 to 40 bars.** — Expanding the decay window directly addresses the excessive factor autocorrelation and high signal turnover observed in the parent, improving the turnover regularizer performance.

