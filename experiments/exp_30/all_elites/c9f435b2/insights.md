# Factor `c9f435b2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`88a25a35`; explore=`b3a86318`; inspirations=`3d70a220`, `0ae380cc`

## Why this mutation
I am shifting the mechanism from a simple Parkinson-volatility-normalized reversal to a liquidity-aware price-discovery signal. By incorporating an Amihud-style illiquidity filter and decomposing returns into overnight and intraday components, I aim to break the high-autocorrelation stagnation while improving RankIC.

## Insights used
- strategy_mutation[harmful][high]
- mechanism_expansion[beneficial][high]
- signal_decomposition[beneficial][high]

## Concrete changes from the parent
1. **Replaced simple Parkinson-volatility scaling with an Amihud-style illiquidity filter (ret.abs() / value).** — This prioritizes reversal in names where price moves are not supported by high ruble turnover, providing a structural mechanism for alpha that is more robust than simple price-range volatility.
2. **Decomposed the signal into overnight gap and intraday price-level components.** — Overnight gaps and intraday moves exhibit distinct microstructure behaviors; combining them with different signs allows for a more nuanced reversal signal that captures liquidity constraints at different parts of the trading day.
3. **Reduced DECAYLINEAR smoothing window from 60 to 10 bars.** — The 60-bar window was causing excessive signal persistence (autocorr ~0.997) and lagging behind market regime changes; a shorter window improves responsiveness while remaining within turnover budget constraints.

