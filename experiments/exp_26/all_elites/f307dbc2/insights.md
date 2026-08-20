# Factor `f307dbc2` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`77157663`; explore=`08802d2a`; inspirations=`64f9e0b9`, `c49901ce`

## Why this mutation
This evolution refines the microstructure pressure signal by introducing a range-based vol-adjustment, which addresses the identified risk-scaling bias. By replacing static scaling with dynamic range-adjustment and tightening the smoothing parameters, we target both the high turnover and instability issues identified in the performance recency and turnover metrics.

## Insights used
- turnover_optimization
- risk_scaling_bias
- microstructure_refinement

## Concrete changes from the parent
1. **Introduced range-based volatility normalization using high/low prices; specifically replaced simple standard deviation with Parkinson-style (log(high/low)^2) scaling.** — Parkinson range volatility is more robust than standard deviation for capturing microstructure price discovery, which helps stabilize risk-scaling across liquid regimes.
2. **Applied DECAYLINEAR to the final signal aggregation instead of simple EMA; set window to 40 bars.** — This increases signal persistence and reduces high-frequency churn, directly targeting the high turnover while maintaining recency for alpha decay.

