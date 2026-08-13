# Factor `627411ae` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f6d4011`; explore=`75ddeeb0`; inspirations=`729483c5`, `33dd23d9`

## Why this mutation
This model integrates an Amihud-based liquidity filter to replace the noisy Parkinson-based vol-gate, addressing the performance bottleneck identified in the usage of volatile microstructure metrics. It also shifts toward a local cross-sectional normalization strategy to improve consistency across market regimes, which directly targets the negative Martin_recency metric observed in parent performance.

## Insights used
- style_diversification
- turnover_optimization
- performance_bottleneck
- mechanism_innovation

## Concrete changes from the parent
1. **Replaced Parkinson-based volatility gating with an Amihud-style liquidity impact measure (abs(ret)/value) as the primary filter for microstructure friction.** — Parkinson-based vol measures are often too reactive to noise; Amihud-style measures capture institutional liquidity frictions directly, reducing crowded momentum-style signals and increasing style diversification.
2. **Replaced global ZSCORE normalization with a rolling 21-bar cross-sectional ranking to adapt to local volatility regimes.** — Global normalization failed to adapt to varying market regimes, causing poor performance consistency; local cross-sectional adaptations improve the Martin_recency metric by reacting to local price-volume dynamics.

