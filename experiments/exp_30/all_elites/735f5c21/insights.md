# Factor `735f5c21` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e01d99ff`; explore=`a9afc4a3`; inspirations=`88afc093`, `ee04f8aa`

## Why this mutation
The signal was significantly improved by addressing the high turnover and instability issues identified in the parent. By combining a volatility-normalized overnight gap with an Amihud liquidity filter and a longer decay-based smoothing window, I reduced churn while capturing more stable, liquidity-aware alpha.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced high-volatility ratio signal with a volatility-normalized, EMA-smoothed overnight gap interaction.** — Normalizing by intraday volatility and applying a stronger EMA smoother reduces signal churn and prevents extreme values during low-volatility periods, directly addressing the high turnover observed in previous iterations.
2. **Incorporated an Amihud-like liquidity filter to dampen signals in illiquid, high-noise environments.** — Liquidity-weighting ensures that our alpha is execution-feasible and focuses on more robust, high-volume names where price signals are more informative and less affected by microstructure noise.

