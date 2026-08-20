# Factor `b641fbef` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f2c5f967`; explore=`96373d54`; inspirations=`1cd8c57a`, `4ada76cd`

## Why this mutation
The parent program suffers from excessive signal turnover (125.9) and a low-persistence EMA window. By increasing the smoothing spans and applying a cross-sectional ZSCORE to the gap component, we stabilize the ranking and reduce the turnover regularizer penalty.

## Insights used
- turnover_regularization
- signal_decomposition
- parameter_tuning

## Concrete changes from the parent
1. **Increased EMA smoothing windows from 5/10 to 40/60 to increase signal persistence.** — High turnover incurs a significant regularizer penalty of 0.315. Extending the EMA duration forces the factor to capture longer-term trends, reducing churn and improving the net PnL.
2. **Applied ZSCORE normalization to the overnight gap component before aggregation.** — Large-cap names with high gaps can dominate the signal if not normalized. ZSCORE ensures the gap component contributes proportionately to the composite factor across the cross-section.

