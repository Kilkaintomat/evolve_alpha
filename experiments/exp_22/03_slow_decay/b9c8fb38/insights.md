# Factor `b9c8fb38` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`d74874ac`; explore=`aa7e29a9`; inspirations=`fdf7e24c`, `5c9ef947`

## Why this mutation
The current model shows high RankIC but suffers from excessive turnover and inconsistency over sub-periods (low martin_recency). I am refining the weightings of microstructure components and applying a DECAYLINEAR smoothing to prioritize recent information and reduce rank volatility, effectively balancing the information horizon with turnover costs.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced EMA smoothing with DECAYLINEAR in the final signal construction and shortened the window.** — DECAYLINEAR gives higher weight to recent information compared to EMA, which improves the recency-weighted Martin ratio and responsiveness, while the shorter window helps track rapid shifts in microstructure anomalies.
2. **Adjusted component weights: increased weight of microstructure (Amihud divergence) and lottery penalty, while reducing momentum reliance.** — Increasing the penalty on lottery-like behavior and microstructure impact helps refine the cross-section selection, filtering out low-quality names that contribute to drawdowns, thereby improving the signal's consistency.

