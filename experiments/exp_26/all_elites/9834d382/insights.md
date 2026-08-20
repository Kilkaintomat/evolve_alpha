# Factor `9834d382` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cfb886b9`; explore=`dbc83b7d`; inspirations=`09d8d118`, `b46e361e`

## Why this mutation
I am introducing a regime-switching logic using Brent oil trends to modulate signal exposure, addressing the inconsistent performance (negative martin_recency) noted in the lineage. Simultaneously, I am replacing the simple 5-day return sum with a decay-weighted reversal mechanism to better align with the momentum decay and improve cross-sectional IC stability.

## Insights used
- strategy_mutation
- mechanism_mutation
- turnover_optimization

## Concrete changes from the parent
1. **Introduced a regime-switching macro-gate using 60-day Brent oil price trends to modulate the factor strength.** — High volatility in macro assets often leads to instability in purely price-based momentum factors; using a Brent-based gate forces the model to scale down exposure during periods of high commodity-driven market stress, improving signal consistency.
2. **Replaced simple 5-day sum reversal with a DECAYLINEAR(ret, 5) mechanism.** — Decay-weighting the reversal component ensures recent price action carries more significance than older data, which helps reduce lag and improves alignment with momentum decay dynamics.
3. **Increased EMA window to 35 for final signal smoothing.** — Increasing the smoothing window reduces high-frequency noise and helps lower annual turnover, addressing the observed signal_turnover_ann excess while maintaining the signal's core information horizon.

