# Factor `e37f5e5c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c795dbf`; explore=`5bc6d64f`; inspirations=`623b3342`, `085dacba`

## Why this mutation
The current model uses a highly style-correlated additive mechanism that suffers from high turnover and turnover-related penalties. By incorporating an overnight/intraday gap decomposition and utilizing Parkinson range-based volatility, I aim to diversify the alpha source and reduce the style correlation while maintaining high t-stats.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][rigid][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Decomposed returns into overnight and intraday components using log-returns.** — Overnight and intraday returns are known to have different risk-return signatures; isolating them helps the model capture uncorrelated alpha and reduces the reliance on aggregate trend momentum.
2. **Replaced simple VWAP drift with a Parkinson range-based volatility gate.** — Parkinson range provides a more robust estimate of intraday volatility using only high and low prices, which dampens the signal during periods of microstructure instability more effectively than absolute price drifts.
3. **Increased EMA smoothing window from 12 to 20.** — Increasing the smoothing window reduces high-frequency noise and lowers annual signal turnover, which directly improves the net fitness by reducing the impact of the turnover regularizer.

