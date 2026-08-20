# Factor `b7278695` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dfd77f5a`; explore=`692caf1c`; inspirations=`cb5b8da5`, `085dacba`

## Why this mutation
The current factor suffers from high turnover and extreme persistence while lacking consistent daily predictive alpha. I am introducing an Amihud illiquidity component to better capture microstructure friction and replacing the aggressive path-quality multiplier with a smoother, additive rank constraint to stabilize the ranking.

## Insights used
- [turnover_reduction][beneficial][high]
- [strategy_mutation][fragile][high]
- [parameter_tuning][rigid][medium]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an Amihud illiquidity proxy and blended it additively with existing microstructure signals.** — Moving from pure price ranges to liquidity-conditioned microstructure signals better captures institutional trading frictions, which are more persistent and less noisy than individual price-driven indicators.
2. **Replaced multiplicative path_quality gating with an additive rank-based adjustment.** — Multiplicative gating causes sudden signal spikes when price crosses threshold levels; additive blending maintains smoother rank transitions and reduces turnover churn.
3. **Applied a 5-day rolling average to the sentiment_divergence component.** — Smoothing high-frequency sentiment signals reduces the influence of overnight noise, increasing the RankIC stability and lowering the overall signal turnover.

