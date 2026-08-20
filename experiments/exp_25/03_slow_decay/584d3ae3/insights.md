# Factor `584d3ae3` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`62a17803`; explore=`2f52a0ce`; inspirations=`a98cc252`, `bd8a78e1`

## Why this mutation
This mutation optimizes the existing high-fitness mechanism by reducing turnover via an extended signal decay window and improving alpha signal consistency through a more robust volatility-adjusted liquidity filter. These changes address the turnover regularizer penalty while preserving the underlying macro-regime-aware microstructure anomaly.

## Insights used
- turnover_optimization
- mechanism_refinement
- strategy_mutation

## Concrete changes from the parent
1. **Extended DECAYLINEAR smoothing window from 60 to 120 bars to lower signal turnover.** — Increasing the smoothing window directly combats the high signal turnover (30.2) identified as a primary fitness drag, stabilizing the ranking and reducing the turnover regularizer penalty.
2. **Refined the liquidity filter by replacing the inverse Amihud with a 60-day moving average of daily turnover stability.** — Replacing a potentially noisy point-in-time inverse Amihud with a more stable volume-stability metric improves signal quality in volatile regimes and provides a more persistent liquidity proxy.

