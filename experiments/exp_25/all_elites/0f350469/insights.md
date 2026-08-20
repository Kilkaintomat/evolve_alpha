# Factor `0f350469` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cdcd9f3e`; explore=`25e417e8`; inspirations=`8253c0c7`, `15b7dd49`

## Why this mutation
I am introducing a multi-horizon microstructure signal by combining a volatility-normalized volume shock with an Amihud illiquidity filter, while parameterizing the lookback windows to allow for better adaptation to market regimes. I am also replacing the simple macro drift with a volatility-weighted trend to improve regime stability and reduce signal churn as suggested by lineage insights.

## Insights used
- turnover_optimization
- strategy_mutation
- microstructure_mechanics
- rigid_parameter
- new_mechanism

## Concrete changes from the parent
1. **Replaced simple volume-based shock with a multi-horizon composite signal (volatility-normalized volume / Amihud illiquidity filter).** — Combining abnormal volume with a liquidity constraint (Amihud) ensures the signal identifies institutional interest rather than just noise, while the illiquidity filter prevents selecting stocks with excessive slippage costs.
2. **Introduced volatility-weighted macro conditioning and parameterized momentum horizons.** — Scaling the currency regime drift by its rolling volatility ensures that the macro-bias is only applied when the regime is stable, reducing false signals during high-volatility, regime-less periods.

