# Factor `7b871320` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`275ce19e`; explore=`1606eedb`; inspirations=`09e4f087`, `d08b6c90`

## Why this mutation
The factor currently suffers from high autocorrelation and extreme inertia due to excessive smoothing. By reducing the smoothing window and introducing a direct price-pressure signal, we aim to improve IC and responsiveness while leveraging the liquidity shock mechanism that is currently underutilized.

## Insights used
- [strategy_mutation]
- [parameter_tuning]
- [policy_bias_optimization]

## Concrete changes from the parent
1. **Reduced final signal smoothing window from 40 to 10 periods.** — High autocorrelation (0.979) and low RankIC suggest the signal is too sluggish. Reducing the window improves responsiveness to recent market shocks while maintaining sufficient persistence.
2. **Introduced VWAP-based price pressure metric: (close - vwap) / close.** — Adding a direct microstructure signal captures intraday price pressure and over/underpricing relative to market volume, diversifying the signal sources beyond simple residual momentum.
3. **Adjusted usd_regime tanh multiplier from 10.0 to 5.0.** — Preserves more nuance in the FX regime signal by preventing the tanh activation from becoming a binary clipper, allowing the trend-following component to scale more gracefully.

