# Factor `128be94a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5c43acdd`; explore=`7f04dc93`; inspirations=`f741e897`, `0cf33bf4`

## Why this mutation
I am combining the robust residual-momentum signal from the successful parent with the volume-weighted volatility mechanism from the exploration parent to create a more stable, liquidity-sensitive alpha. By introducing a 60-day macro filter and doubling the EMA smoothing window, I address the high-turnover churn issue and align the signal with persistent structural regimes.

## Insights used
- turnover_control
- mechanism_extension
- strategy_mutation

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity impact measure (price-volume interplay) to replace raw volume scaling.** — This change replaces a simple relative volume filter with a more structural measure of price-per-unit-volume, which better captures how much 'cost' a trade exerts on the order book, potentially improving RankIC.
2. **Increased signal smoothing from 30 to 60 days for EMA components.** — High turnover and excessive autocorr-induced churn triggered a large turnover penalty in the fitness function. Smoothing the final signal stabilizes the ranking and reduces unnecessary trade execution costs.
3. **Conditioned the entire signal on a 60-day USDRUB trend regime filter.** — Adding macro conditioning helps the factor avoid regimes where the currency-linked risk dominates the idiosyncratic alpha, directly addressing the poor Martin recency observed in earlier iterations.

