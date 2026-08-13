# Factor `85d425db` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ae084833`; explore=`67fa6b8b`; inspirations=`51d455c9`, `60eaaf9c`

## Why this mutation
This evolution combines microstructure-driven alpha with adaptive regime-switching to balance performance and turnover. I integrated Parkinson-range volatility scaling to address the Martin ratio deficiency while maintaining the macro-conditional alpha structure that proved effective in lineage.

## Insights used
- turnover_optimization
- mechanism_expansion
- signal_optimization

## Concrete changes from the parent
1. **Integrated Parkinson-range volatility scaling; specifically using (HIGH/LOW)^2 as a robust range-based volatility proxy.** — Volatility scaling normalizes signals during high-noise regimes, directly addressing the low Martin ratio and inconsistent profit consistency observed in parent metrics.
2. **Implemented regime-switching logic using exponential decay of the macro-trend signal; specifically scaled by a 30-day USDRUB trend.** — This mechanism allows the strategy to dampen or amplify signals based on exogenous macro-environments, decoupling alpha from pure price-volume noise and improving beta-neutrality.
3. **Adjusted EMA smoothing window to 45 bars to optimize the balance between signal-decay horizon and annual signal turnover.** — Previous 20-bar windows led to excessive turnover (53.7); increasing the window reduces transaction costs and improves signal stability without fully sacrificing responsiveness.

