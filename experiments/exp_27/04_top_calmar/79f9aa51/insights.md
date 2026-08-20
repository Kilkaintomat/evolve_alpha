# Factor `79f9aa51` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`744ab6b8`; explore=`75b52fb2`; inspirations=`8b4c3c51`, `d3df829f`

## Why this mutation
The current alpha suffers from high turnover and style crowding due to the EMA(35) smoothing and simple VWAP/Volume components. I am introducing a rank-normalized liquidity-adjusted signal that uses median-based abnormal volume and an overnight-gap interaction to reduce noisy trade churn while enhancing signal responsiveness to structural liquidity shocks.

## Insights used
- turnover_reduction
- strategy_mutation
- signal_optimization

## Concrete changes from the parent
1. **Replaced simple volume mean with a median-based abnormal volume component.** — Median-based filters are more robust to outliers and transient volume spikes, which prevents the factor from overreacting to noise and reduces unnecessary turnover.
2. **Increased temporal smoothing span and incorporated overnight gap components.** — Extending the EMA span reduces signal churn, while adding the overnight gap (open/close relation) introduces microstructure information independent of the intraday VWAP, helping to decorrelate the signal from standard reversal factors.

