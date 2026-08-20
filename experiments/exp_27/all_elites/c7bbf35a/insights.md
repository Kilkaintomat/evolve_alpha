# Factor `c7bbf35a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3a1847f5`; explore=`ee19acfc`; inspirations=`372753ca`, `1f5e5aa4`

## Why this mutation
The previous open-volume correlation and simple value-moving-average factors were noise-sensitive and stylistically redundant. I have replaced them with a mechanism capturing the interaction between daily price range (Parkinson volatility proxy) and relative turnover to identify liquidity-driven anomalies, while applying EMA smoothing to enforce persistence and reduce unnecessary turnover.

## Insights used
- [mechanism_selection][harmful][high]
- [turnover_optimization][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Implemented a liquidity-microstructure signal based on the relative ratio of turnover to price range (high-low).** — This replaces noise-prone volume signals with a more robust measure of price-volume interplay. By normalizing volume turnover against the daily price range, the factor distinguishes between liquidity and volatility-driven price movement.
2. **Applied EMA smoothing to the cross-sectional factor output.** — High turnover (111.8 in previous runs) negatively impacts fitness. Smoothing the signal with EMA ensures temporal persistence, reducing the turnover regularizer penalty significantly while maintaining alpha capture.

