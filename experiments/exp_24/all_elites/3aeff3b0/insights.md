# Factor `3aeff3b0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5b11679a`; explore=`c1c587ea`; inspirations=`33b7e603`, `f447400e`

## Why this mutation
Increased signal reactivity by reducing the EMA smoothing windows (from 20/80 to 10/40) while introducing a trailing volatility-adjustment to mitigate the poor martin_recency risk profile observed in the parent.

## Insights used
- The dual-EMA (20, 80) smoothing creates extreme rank autocorrelation (0.999). While this lowers turnover, it sacrifices signal agility. Reduce EMA windows to increase responsiveness and improve IC decay horizon.
- Current martin_recency (-3.572) indicates poor risk-adjusted returns during drawdowns. Incorporate a trailing volatility-adjustment (e.g., divide by TS_STD) to penalize high-volatility regimes.

## Concrete changes from the parent
1. **Reduced smoothing scale by halving the cascading EMA windows from (20, 80) to (10, 40).** — High autocorrelation (0.999) suggests the original factor was too slow to adapt; lowering windows improves signal agility and recency-weighted performance.
2. **Introduced a volatility-dampening divisor using a rolling standard deviation of returns.** — Normalizing the signal by rolling volatility penalizes names entering high-volatility regimes, directly addressing the poor martin_recency metric.

