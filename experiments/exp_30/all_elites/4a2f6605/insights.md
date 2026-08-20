# Factor `4a2f6605` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`cee72b8c`; inspirations=`f409f5c4`, `0ab675f1`

## Why this mutation
This hybrid approach combines the price-based momentum structure of Parent 1 with the volume-based liquidity dynamics of Parent 2, while incorporating smoothing to address turnover penalties. By replacing binary gaps with a continuous normalized price-volume interaction and applying a decay function, the factor improves rank stability and residual alpha capture.

## Insights used
- turnover_reduction
- strategy_mutation
- threshold_tuning
- mechanism_expansion
- performance_bottleneck

## Concrete changes from the parent
1. **Replaced binary price gap momentum with a continuous VWAP-to-close deviation scaled by volume-based liquidity pressure.** — Moving from a binary 'GREATER' condition to a continuous, volume-normalized deviation allows the model to differentiate the magnitude of price trends, which better captures stock-specific alpha and reduces dependence on broad market beta.
2. **Applied DECAYLINEAR smoothing to the final factor output to improve persistence.** — High raw turnover was a performance bottleneck in both parents. Applying a 10-bar linear decay reduces signal noise and rank churn, effectively lowering the turnover regularizer penalty.

