# Factor `45a1b5ff` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`57160801`; explore=`ee04f8aa`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
I am introducing a liquidity-conditioned mean-reversion signal that balances responsiveness with cost control. By replacing the noisy additive momentum with a residualized price-pressure mechanism and applying a longer-term decay, I expect to reduce signal turnover while maintaining predictive RankIC.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the additive momentum sum with a residualized liquidity-conditioned reversal mechanism.** — The previous additive sum of returns and ranges produced excessive turnover and noise. By using price pressure (close/vwap) conditioned by the Amihud illiquidity proxy, we focus on liquidity-based mean reversion which is more structural and less noisy than simple price-level movements.
2. **Increased signal smoothing from 10-20 bar windows to a longer 60-bar EMA.** — High signal turnover (700+) was severely penalizing fitness. A longer decay filter stabilizes the ranking, reduces commission costs, and increases the effective information horizon of the signal.

