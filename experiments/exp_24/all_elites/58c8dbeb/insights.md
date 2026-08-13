# Factor `58c8dbeb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8a90f8b8`; explore=`4af5ad43`; inspirations=`6c99b1f0`, `b63cacf7`

## Why this mutation
I am combining microstructure price-volume divergence with a volatility-weighted decay mechanism to address the high turnover and low information horizon observed in the lineage. By replacing the brittle 250-bar REGBETA with a simpler, more responsive price-volume pressure signal, I aim to improve signal quality while maintaining market-neutral properties through cross-sectional ranking.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Implemented a liquidity-aware price pressure factor combining VWAP-divergence with volume-based scaling.** — VWAP-divergence captures microstructure execution bias, while volume-based scaling (turnover ratio) weights the signal toward more reliable liquidity regimes, reducing noise.
2. **Introduced a 60-bar decay-weighted smoothing mechanism for the raw signal.** — Extending the smoothing window from 10 to 60 bars stabilizes the rank signals, significantly reducing the turnover penalty which was the primary drag on the fitness of recent mutations.

