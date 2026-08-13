# Factor `2a81fce6` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`561138df`; explore=`451aef62`; inspirations=`ba8d40c3`, `e57e528e`

## Why this mutation
The current mechanism is strong but suffers from high turnover and style overlap. I am optimizing the signal persistence by introducing linear decay smoothing and refining the trend window to improve responsiveness and IC t-stats.

## Insights used
- strategy_mutation
- turnover_optimization
- matrix_reinitialization

## Concrete changes from the parent
1. **Apply DECAYLINEAR to the final signal composite and refine the trend window.** — DECAYLINEAR reduces signal volatility by giving more weight to recent information while allowing previous states to fade, which helps decrease the high turnover (67.5) and improve rank autocorrelation. Reducing the trend window from 126 to 63 days better aligns with the 40-bar decay horizon to capture MOEX-specific regime shifts faster.
2. **Replace the macro-regime additive scaling with a normalized multiplicative mask.** — The additive (1.0 + macro_regime) often leads to signal instability; a multiplicative mask ensures the macro context directly modulates signal magnitude without shifting the mean, preserving the cross-sectional ranking distribution.

