# Factor `d751a6fb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26767fd3`; explore=`5b212941`; inspirations=`ba9fc6d1`, `8a90f8b8`

## Why this mutation
The current factor suffers from extreme persistence (autocorr=0.998) and a low ICIR. By reducing the smoothing window and introducing an explicit microstructure friction component using High/Low ratios (a simplified Corwin-Schultz proxy), we increase signal responsiveness and capture transient liquidity information while maintaining low turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Reduced signal smoothing window and introduced microstructure-based liquidity proxy.** — Decreasing DECAYLINEAR from 60 to 20 bars increases signal reactivity to capture short-term microstructure alpha. Adding a High/Low ratio proxy (Corwin-Schultz spread estimator) captures liquidity frictions, diversifying the source of alpha away from pure price-volume correlation.

