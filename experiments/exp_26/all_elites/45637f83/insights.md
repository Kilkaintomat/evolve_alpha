# Factor `45637f83` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0734c973`; explore=`7c0e802e`; inspirations=`62a1979f`, `76cf32dd`

## Why this mutation
This evolution combines a robust trend-momentum mechanism with a new macro-regime filter based on USDRUB volatility to address the documented martin_recency decline. By layering a liquidity-dampening gate over the microstructure component, we aim to stabilize turnover and improve the beta-neutral book's Sharpe ratio.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Integrated an USDRUB volatility-based regime filter into the final signal synthesis.** — Adding macro-conditioning filters helps adapt the factor to changing market environments, reducing sensitivity during periods of high FX volatility which often destabilize the MOEX residual returns.
2. **Replaced the static vol_gate with an EMA-smoothed liquidity gate using turnover.** — Smoothing the liquidity gate reduces signal chatter and churn, directly addressing the high turnover and signal sensitivity observed in the parent lineage.

