# Factor `7b653c7f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b46e361e`; explore=`cd0d1c57`; inspirations=`dfd77f5a`, `8c87db97`

## Why this mutation
I am synthesizing the high-persistence trend mechanisms with a localized short-term reversal and a regime-aware volatility gate to reduce turnover and drawdown. This addresses the high signal-turnover penalty and inconsistent performance (martin_recency) observed in the current lineage.

## Insights used
- turnover_optimization
- strategy_mutation
- policy_bias

## Concrete changes from the parent
1. **Introduced a regime-switching coefficient on the trend factor and extended lookbacks to 252 days.** — Extending lookbacks increases signal persistence and reduces turnover regularizer penalties. A regime-switching coefficient based on market returns prevents over-leveraging momentum during high-volatility market transitions.
2. **Integrated an Amihud-style liquidity impact measure and replaced raw ZSCORE weights with liquidity-conditioned scaling.** — Amihud proxies capture structural liquidity risk better than simple turnover ratio, helping to reduce the style correlation with plain-vanilla momentum and improving the robustness of the microstructure reversion component.

