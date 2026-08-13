# Factor `f5b7040c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3a1847f5`; explore=`a3c97a5c`; inspirations=`372753ca`, `1f5e5aa4`

## Why this mutation
The current mechanisms are noise-sensitive (open-volume correlation) and ineffective (IMIN-based recency). I am replacing these with a structural liquidity-microstructure anomaly using Corwin-Schultz spread proxy (high/low price ratio) combined with volume-weighted persistence to reduce turnover and increase signal quality.

## Insights used
- mechanism_design
- information_horizon
- turnover_optimization

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread proxy using rolling high/low ratios to capture microstructure frictions, combined with EMA smoothing for persistence.** — High/low ranges serve as a proxy for bid-ask spreads (liquidity cost); smoothing this via EMA addresses the excessive turnover and short information decay observed in previous iterations.

