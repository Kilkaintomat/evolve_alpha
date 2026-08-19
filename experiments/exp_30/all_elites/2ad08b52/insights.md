# Factor `2ad08b52` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`96233962`; explore=`db9206d5`; inspirations=`51d9f814`, `24897946`

## Why this mutation
I have replaced the redundant price-based RSI mechanism with a robust microstructure signal: the divergence between close price and VWAP, normalized by the Parkinson range vol to dampen noise. This shift moves the factor away from crowded momentum space toward liquidity-friction exploitation, while DECAYLINEAR smoothing directly addresses the high turnover penalty identified in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [new_mechanism][beneficial][high]
- [turnover_optimization][rigid][high]

## Concrete changes from the parent
1. **Replaced return-based RSI with a VWAP-close divergence signal normalized by Parkinson range volatility.** — Return-based momentum signals are crowded and saturated. VWAP divergence measures institutional execution pressure, and Parkinson volatility normalization makes the signal robust to intraday price swings.
2. **Added DECAYLINEAR (90-bar) smoothing to the raw alpha signal.** — High turnover (725.4+) penalizes fitness. Increasing the information horizon via decay-weighted operators improves signal persistence and reduces churn.

