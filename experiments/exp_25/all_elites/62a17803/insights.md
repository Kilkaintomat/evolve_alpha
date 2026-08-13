# Factor `62a17803` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775c3483`; explore=`15949548`; inspirations=`014ce496`, `ac5efc83`

## Why this mutation
I am introducing a liquidity-adjusted residual momentum signal that combines relative turnover with price-volume correlations to reduce signal noise and capture microstructure frictions. This approach addresses the high turnover of simple momentum while diversifying away from crowded clones by focusing on idiosyncratic liquidity shocks.

## Insights used
- strategy_mutation: Introduce abnormal volume or VWAP-based metrics
- mechanism_innovation: Incorporate cross-sectional liquidity anomalies
- turnover_reduction: The signal turnover is too high, leading to a large regularizer.

## Concrete changes from the parent
1. **Introduced a liquidity-adjusted volume-price correlation signal.** — By scaling volume-price correlation by relative daily turnover (volume/shares), we focus the signal on names with meaningful activity, avoiding price-volume noise in low-liquidity or high-cap stagnant stocks.
2. **Implemented a shorter 63-bar rolling beta window for residualization.** — A 63-bar window is more responsive to modern market volatility regimes than a static 250-bar window, resulting in cleaner residual returns for the alpha signal.

