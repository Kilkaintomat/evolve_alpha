# Factor `fab8948b` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`5b023ca6`; explore=`fdca5b97`; inspirations=`d72c9034`, `856b7297`

## Why this mutation
The mutation addresses the high signal turnover and poor consistency identified in the parent by introducing a multi-scale smoothing mechanism and regime-aware normalization. By replacing the high-churn penalty with a more robust volatility-adjusted decay and incorporating an exogenous macro-filter, the factor is expected to improve its information horizon and stabilize its performance across market regimes.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the high-frequency rank-change penalty with a volatility-normalized decay mechanism; specifically used 20-day EMA of the raw alpha signal divided by rolling volatility.** — The previous penalty was overly sensitive, leading to the excessive churn reflected in the high signal_turnover_ann. Volatility-normalized smoothing provides a more stable, adaptive signal that persists longer through T+1 execution windows.
2. **Incorporated USDRUB price trends as a macro-regime filter; calculated as a 120-day rolling correlation of the stock against USDRUB returns.** — Evidence from the lineage suggests current factors lack regime-awareness. Macro-correlation provides a structural filter that distinguishes idiosyncratic alpha from external market sensitivities, improving the Martin recency and consistency.

