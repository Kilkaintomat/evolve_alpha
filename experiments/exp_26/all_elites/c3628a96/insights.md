# Factor `c3628a96` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`716cb3e1`; explore=`742c3cb6`; inspirations=`79743b89`, `1f2a17b6`

## Why this mutation
I introduced a regime-aware volatility gate using a broader Parkinson range and integrated a structural VWAP-reversion component to improve signal precision. This hybrid approach targets the turnover reduction requested by the lineage while leveraging the robust mechanism of the provided parent.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a non-linear Parkinson volatility gate using a 120-day lookback for improved regime stability.** — High volatility often leads to signal noise; using a longer-lookback Parkinson range helps identify stable regimes, reducing reliance on noisy short-term spikes.
2. **Implemented a VWAP-deviation component combined with a volume-weighting filter.** — VWAP reversion acts as a structural anchor to momentum, and weighting it by volume helps filter out low-conviction microstructure noise, stabilizing the ranking.

