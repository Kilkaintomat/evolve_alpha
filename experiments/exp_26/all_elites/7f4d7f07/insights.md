# Factor `7f4d7f07` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`77157663`; explore=`08802d2a`; inspirations=`64f9e0b9`, `f837b192`

## Why this mutation
The current parent shows strong performance but suffers from extremely high signal turnover and costs. By incorporating a decay-weighted trend component and reducing the sensitivity of the risk gate, we expect to lower the turnover penalty while maintaining the alpha captured in the microstructure-pressure mechanism.

## Insights used
- turnover_optimization
- risk_scaling_bias

## Concrete changes from the parent
1. **Replace simple EMA smoothing with DECAYLINEAR for the trend component to increase signal persistence while reducing turnover.** — DECAYLINEAR weighting emphasizes recent data while maintaining a longer memory compared to standard EMA, which helps stabilize signal ranking and reduces the high turnover observed in the parent.
2. **Modify the risk-gate normalization from a simple volatility inverse to a range-based Parkinson volatility gate.** — Parkinson volatility provides a more robust range-based risk estimate that is less sensitive to transient noise than closing-price volatility, leading to more stable cross-sectional ranking and better beta-neutral book performance.

