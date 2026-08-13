# Factor `612f8d23` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`76cf32dd`; explore=`71842baf`; inspirations=`775bc0bd`, `fab8948b`

## Why this mutation
This mutation targets the excessive churn and inconsistent performance of the previous strategy by integrating a structural volume-price correlation signal and applying a robust decay-based smoothing mechanism. By combining liquidity-aware momentum with a macro-regime gate, we improve signal stability and broaden the factor's information horizon.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][beneficial][medium]
- [policy_optimization][beneficial][high]

## Concrete changes from the parent
1. **Integrated a Price-Volume Correlation component to filter momentum signals.** — Adding TS_CORR(adj_close, volume, 60) quantifies the sustainability of momentum, ensuring that price moves are backed by volume flow, which reduces speculative noise and stabilizes the alpha signal.
2. **Replaced simple EMA smoothing with DECAYLINEAR to improve information persistence.** — DECAYLINEAR(..., 60) prioritizes recent information while providing a structural 'memory' that reduces high-frequency rank flipping, effectively lowering annual signal turnover and improving autocorrelation.
3. **Standardized macro-regime gating using USDRUB volatility-adjusted trends.** — Scaling by volatility ensures the gate is more robust to regime shifts; using a rolling mean of returns as a directional filter creates a more reliable trend-following component.

