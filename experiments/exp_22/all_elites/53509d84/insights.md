# Factor `53509d84` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f96c32e8`; explore=`ba949d19`; inspirations=`4d17db06`, `ddd23a8f`

## Why this mutation
I am introducing a macro-conditioned regime filter using USDRUB to neutralize time-series noise, while concurrently replacing the overly-persistent 60-day momentum with a path-quality metric (distance to 252-day high). These changes aim to improve the poor consistency (Martin_recency) and diversify the style correlation by shifting away from standard momentum anchors as suggested by the lineage insights.

## Insights used
- [signal_stagnation][fragile][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][neutral][low]

## Concrete changes from the parent
1. **Introduced macro-conditioning by multiplying the composite signal with the sign of the 20-day USDRUB trend.** — This mechanism forces the factor to adapt to FX-linked regime shifts, directly addressing the poor consistency (Martin_recency) observed in the lineage and reducing sensitivity to market-phase noise.
2. **Replaced 60-day simple return momentum with a normalized distance-to-252-day-high metric.** — The 60-day momentum was identified as a crowded style anchor; moving to a distance-to-high metric provides a more nuanced path-quality signal that lowers style_max_corr while maintaining trend-following utility.

