# Factor `78aed7bd` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e9adc88b`; explore=`e46cd16f`; inspirations=`e466e03f`, `3fd93053`

## Why this mutation
The current alpha suffers from excessive turnover penalty (signal_turnover_ann: 65.3) despite strong signal performance (selection_pnl: 1.93). By increasing the smoothing window and refining the non-linear interaction terms, this version stabilizes ranks and reduces regularizer drag while maintaining the core microstructure insights.

## Insights used
- The signal turnover (65.3) is too high, leading to excessive decay of fitness (turnover_reg: 0.163).
- Current decay (25) is insufficient to reduce turnover (65.3). Increase DECAYLINEAR to 60-90 to align with standard institutional holding periods.
- The selection_pnl (1.93) is positive while fitness is negative, confirming that turnover costs are the primary bottleneck.

## Concrete changes from the parent
1. **Increased temporal smoothing window from 25 to 75 bars using DECAYLINEAR.** — Extending the decay window significantly reduces rank churn, thereby lowering the annual turnover and the associated penalty, which directly addresses the bottleneck identified in the fitness metrics.
2. **Normalized the non-linear interaction term by replacing ZSCORE(flow) with a more stable, volatility-scaled component.** — Simplified the interaction logic (pressure * sign(flow)) to reduce noise and prevent extreme microstructure shocks from disproportionately impacting the cross-sectional ranking.

