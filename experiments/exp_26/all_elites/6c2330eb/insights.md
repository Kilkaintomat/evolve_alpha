# Factor `6c2330eb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`45637f83`; explore=`76e1a172`; inspirations=`bee5edcc`, `cb7f027f`

## Why this mutation
The prior iteration suffered from excessive turnover due to noisy microstructure proxies and unstable regime scaling. This mutation introduces a robust, rank-based liquidity-aware mean reversion signal and filters the macro-regime dampener using sign-directional logic rather than absolute magnitude to improve signal information density.

## Insights used
- turnover_reduction
- policy_bias
- strategy_mutation

## Concrete changes from the parent
1. **Replaced absolute volatility-based regime filters with sign-sensitive directional macro-scaling.** — Absolute magnitude filters often suppress signals regardless of the trend direction; using the sign of the USDRUB trend preserves information during regime transitions, improving adaptive alpha.
2. **Implemented rank-based signal normalization and deeper EMA smoothing.** — Replacing ZSCORE with RANK and extending EMA windows to 120-252 bars ensures stationarity and reduces signal churn, directly addressing the high turnover and regularizer costs observed in previous generations.

