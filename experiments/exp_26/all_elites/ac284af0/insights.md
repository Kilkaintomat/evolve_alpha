# Factor `ac284af0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5246652a`; explore=`2d91b5c2`; inspirations=`41af55b2`, `f682febc`

## Why this mutation
I addressed the excessive smoothing and high turnover by reducing the EMA window from 25 to 10 days, directly acting on the turnover_optimization insight. To improve regime awareness and the poor Martin ratio, I introduced a macro-conditioned tilt using Brent and USDRUB trends, which should better adapt the factor to changing market environments.

## Insights used
- turnover_optimization: High factor_autocorr_raw (0.984) and signal_turnover_ann (31.0) suggest over-smoothing. The 25-day EMA is likely too slow, causing lag and high turnover regularizer impact on fitness.
- strategy_mutation: The Martin ratio (-3.466) is poor, indicating inconsistent returns prone to large drawdowns (mdd 0.4173). The factor lacks regime awareness; incorporate macro-conditioned tilts to improve consistency.

## Concrete changes from the parent
1. **Reduced the smoothing EMA window from 25 days to 10 days to increase signal responsiveness.** — High autocorrelation and turnover metrics suggested the signal was lagging significantly. A shorter EMA window allows the factor to adapt faster to new information, reducing the opportunity cost of signal lag.
2. **Added a macro-regime gate based on 60-day trends in Brent and USDRUB.** — The factor was struggling with consistency across different market regimes. By scaling the signal by the absolute trend of macro drivers, the factor now effectively de-prioritizes trading during high-uncertainty or regime-shift periods, which should stabilize performance.

