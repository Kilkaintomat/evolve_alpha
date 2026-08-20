# Factor `33e19dc7` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b33ba2bc`; explore=`d35bbcb6`; inspirations=`af7c81a8`, `e72c392b`

## Why this mutation
The original factors relied on redundant price/volume patterns (high style correlation) or volatile, high-turnover mechanics. By introducing a microstructure-based liquidity anomaly (Amihud-style) and incorporating a volatility-weighted relative price position, the new factor targets structural inefficiencies while maintaining a balanced turnover profile.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_reinitialization]

## Concrete changes from the parent
1. **Implemented a liquidity-normalized price momentum mechanism using the Amihud proxy (Return / Value) to capture price impact anomalies.** — This mechanism replaces the redundant time-series volatility signal, reducing library crowding (lowering style_max_corr) and targeting structural microstructure inefficiencies.
2. **Incorporated a volatility-adjusted intraday price range to normalize signal intensity across stocks.** — Normalizing by the Parkinson-like range (High-Low) improves the Martin ratio by penalizing speculative spikes in volatile, junk-rated names.

