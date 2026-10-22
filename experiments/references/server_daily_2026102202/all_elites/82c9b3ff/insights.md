# Factor `82c9b3ff` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3f82ccbd`; explore=`f2cb7e3e`

## Why this mutation
The current volatility and reversal factors are style-saturated clones. By shifting to a price-volume microstructure mechanism (VWAP deviation normalized by intraday range), I capture liquidity-based inefficiencies distinct from momentum, addressing the redundancy identified in lineage insights.

## Insights used
- mechanism_redundancy
- feature_engineering
- mechanism_innovation

## Concrete changes from the parent
1. **Implemented a microstructure-based price-volume divergence factor: (Close - VWAP) / (High - Low).** — This captures intraday pressure—when price closes significantly away from the volume-weighted average relative to the day's range, it often indicates persistent liquidity demand or supply imbalance. This mechanism is distinct from momentum and reversal, reducing style correlation with saturated archive entries.
2. **Applied cross-sectional Z-scoring and time-series smoothing using DECAYLINEAR.** — Normalizing with Z-score ensures cross-sectional robustness, while DECAYLINEAR smoothing reduces the high turnover observed in previous volatility/reversal factors, aligning the signal's information horizon with the market's predictive decay.

