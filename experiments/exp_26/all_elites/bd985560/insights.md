# Factor `bd985560` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`efd33ac7`; explore=`5e94e363`; inspirations=`da075b88`, `5f5de88a`

## Why this mutation
I integrated a liquidity-beta component to filter for systemic microstructure shocks and replaced the rigid rank penalty with a volatility-normalized adjustment. This targets high turnover and signal noise, addressing the inconsistent performance (martin_recency) observed in the lineage while maintaining the effective microstructure-composite mechanism.

## Insights used
- turnover_optimization
- mechanics_refinement
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a liquidity-beta filter by calculating the correlation between individual stock volume and market-wide turnover.** — This filters out stocks whose intraday pressure is driven solely by noise vs. systemic liquidity shifts, improving the signal-to-noise ratio in the beta-neutral book.
2. **Replaced the brittle rank-change penalty with a volatility-weighted adjustment using TS_STD.** — Normalizing the signal change by its own volatility ensures that the turnover-reduction mechanism scales appropriately with market conditions instead of using a rigid 0.2 constant.

