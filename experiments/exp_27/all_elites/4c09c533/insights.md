# Factor `4c09c533` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`66b3c91b`; explore=`309389b7`; inspirations=`6f4c00a1`, `4374ade1`

## Why this mutation
The current signal suffers from high turnover and low decay, leading to a negative fitness penalty. I am replacing the simple volume-weighted pressure with a robust, volume-flow anomaly (cumulative daily turnover ratio shifts) and increasing the decay horizon significantly (from 20 to 63 bars) to reduce rank churn and align with structural institutional rebalancing cycles.

## Insights used
- information_decay
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced short-term price-VWAP pressure with a cumulative turnover-based flow signal scaled by long-term decay.** — The previous pressure-based signal was too noisy and high-turnover. Using cumulative turnover shifts captures sustainable liquidity flow, which is more robust for mid-to-long term alpha.
2. **Extended the DECAYLINEAR smoothing window from 20 to 63 bars.** — Institutional rebalancing typically occurs on quarterly horizons; 63 bars reduces the regularizer penalty and improves signal stability, addressing the high signal_turnover_ann observed.

