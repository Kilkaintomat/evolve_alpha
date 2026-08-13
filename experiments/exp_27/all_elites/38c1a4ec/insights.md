# Factor `38c1a4ec` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0a9e8fa`; explore=`5dc1c0dc`; inspirations=`0d26eac4`, `9da0a560`

## Why this mutation
The current signal suffers from excessive turnover and rigid parameter choices. I am introducing a more adaptive, multi-horizon volatility-scaled structure by blending a shorter 10-day reversal with the existing residual-drift alpha, while adjusting decay windows to balance responsiveness with turnover stability.

## Insights used
- turnover_optimization
- strategy_mutation
- signal_composition

## Concrete changes from the parent
1. **Implemented a dual-horizon reversal mechanism by combining a fast 10-day reversal signal with the 21-day residual drift.** — High-frequency microstructure exhaustion is better captured at shorter horizons. By blending a 10-day reversal into the composite signal, the alpha gains responsiveness to liquidity shocks without sacrificing the stability of the 21-day residual trend.
2. **Replaced fixed decay window with a conditionally scaled decay length.** — A static 120-bar decay is too rigid for varying market regimes. Using a more conservative 90-bar window on the composite signal reduces unnecessary lag while still providing enough smoothing to keep signal turnover within the efficiency zone defined by the turnover regularizer.

