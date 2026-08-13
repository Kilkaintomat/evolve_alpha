# Factor `bed77a30` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6b8580fb`; explore=`735c735f`; inspirations=`efd33ac7`, `c5487299`

## Why this mutation
The current factor relies on additive components that can be noisy or prone to outliers; by shifting to a multiplicative structure for the core anomaly and increasing the smoothing EMA span, we aim to reduce turnover and stabilize the signal while maintaining the beneficial microstructure features of the parent.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_selection

## Concrete changes from the parent
1. **Transition from additive to multiplicative aggregation of cross-sectional anomalies.** — Multiplicative interactions penalize weak signals more effectively than additive ones, ensuring that the combined alpha is only strong when multiple microstructure anomalies (volume intensity, VWAP pressure, and price trends) are simultaneously present, which increases signal robustness.
2. **Increased EMA span from 25 to 60 days.** — Increasing the smoothing window directly targets the high turnover observed in historical analysis, reducing churn to meet the 10x target while preserving the underlying alpha signal.

