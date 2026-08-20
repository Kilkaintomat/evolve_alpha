# Factor `e0af1d09` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2b6cfe2b`; explore=`646e488d`; inspirations=`0d8f5832`, `188b2ee3`

## Why this mutation
I introduced a macro-conditioned trend momentum mechanism to reduce style correlation with standard momentum and integrated the overnight gap to capture microstructure alpha. This addresses the need for non-crowded signals while improving sign consistency via a volatility-adjusted trend strength metric.

## Insights used
- [mechanism_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]
- [threshold_tuning][fragile][low]

## Concrete changes from the parent
1. **Integrated an overnight gap return component into the signal logic.** — Overnight returns capture unique microstructure information (e.g., news diffusion) that is ignored by pure trend followers; this adds a new source of alpha to the factor.
2. **Conditioned the trend signal on the USDRUB exchange rate trend using SLOPE_T.** — Linking the trend momentum to a key macro driver (USD/RUB) helps differentiate the source of performance, reducing crowding and style correlation with standard momentum factors.
3. **Replaced the additive constant in the volatility denominator with a smoother, non-linear dampening function.** — This prevents extreme volatility spikes from causing NaNs or excessive signal noise, stabilizing the factor's cross-sectional ranking.

