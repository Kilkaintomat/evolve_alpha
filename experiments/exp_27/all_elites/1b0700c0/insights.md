# Factor `1b0700c0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`01ae5e4a`; explore=`ed435038`; inspirations=`188b8969`, `fe81bbda`

## Why this mutation
Combining the flow-based alpha mechanism with a targeted turnover reduction and liquidity-adaptive regime filter. The current high turnover penalty necessitates a switch to a smoother, regime-adjusted signal decay, while maintaining the tail-amplifying power of the flow conviction measure.

## Insights used
- turnover_optimization
- liquidity_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a sigmoid-based liquidity-impact filter and regime-aware scaling.** — Replacing noisy raw Amihud filters with a smoother cross-sectional ranking of liquidity impact reduces signal volatility; regime-aware scaling ensures the factor is less aggressive in high-volatility, low-liquidity phases.
2. **Adjusted temporal smoothing from 30 to 50 days.** — Increasing the decay window significantly lowers signal turnover (the primary fitness drag) while maintaining the structural information horizon required to avoid the pitfalls of short-term noise.

