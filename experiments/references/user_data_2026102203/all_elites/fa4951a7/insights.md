# Factor `fa4951a7` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f3eb8cd3`; explore=`ba2ddd11`

## Why this mutation
The current factors rely on saturated price-momentum and simple volatility heuristics. I am replacing these with a microstructure-based mechanism (price-to-VWAP deviation) normalized by liquidity (Amihud-style ratio) to capture mean-reversion in short-term order flow imbalances, which is distinct from the deprecated momentum/reversal families.

## Insights used
- strategy_mutation
- mechanism_discovery
- policy_bias_optimization

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned price-to-VWAP deviation signal.** — By measuring the relative deviation of the close price from the daily VWAP, we capture intraday microstructure pressure. Normalizing this by absolute daily returns (a proxy for market impact/Amihud) helps identify stocks that are trading away from their volume-weighted average price due to liquidity shocks, creating a robust, non-momentum alpha signal.

