# Factor `ff8096b7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`74fafae8`; explore=`7da58e2a`; inspirations=`f1509979`, `5c9ef947`

## Why this mutation
I am addressing high turnover by significantly increasing EMA lookbacks and incorporating a cross-sectional sector-neutralization mechanism to reduce crowding. This strategy balances structural alpha capture with disciplined turnover control to improve the fitness-to-turnover ratio.

## Insights used
- [turnover_reduction][beneficial][high]
- [policy_bias][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Increased EMA lookback windows for volatility and liquidity components to >120 days.** — Longer lookbacks enforce signal persistence and reduce high-frequency rank-churn, directly addressing the high turnover penalty observed in the lineage.
2. **Implemented cross-sectional sector-neutralization at the late stage of signal construction.** — Sector-neutralization penalizes crowded trades within industry clusters, reducing style overlap and ensuring the signal is driven by idiosyncratic security performance rather than sector-wide movements.

