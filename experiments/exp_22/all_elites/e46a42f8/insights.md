# Factor `e46a42f8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f6708fe3`; explore=`8d805f9d`; inspirations=`cd03cd5d`, `62f79f00`

## Why this mutation
The current signal suffers from high turnover and noise due to aggressive short-term smoothing. By extending the momentum and lottery lookback windows and replacing the sensitive macro-multiplier with a smoother volatility-adjusted residual trend, we aim to stabilize the signal and improve the RankIC while retaining structural alpha.

## Insights used
- turnover_regularization
- strategy_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Increased lookback windows for momentum (60 to 126) and lottery (40 to 126) to improve signal persistence and reduce churn.** — Longer windows act as natural low-pass filters, reducing signal sensitivity to daily noise and lowering turnover, which is essential to mitigate the regularizer penalty.
2. **Replaced the binary USDRUB macro-multiplier with a volatility-scaled residual trend mechanism.** — Binary multipliers introduce sharp, erratic signal flips in range-bound regimes; volatility-scaling provides a smoother, more robust way to gauge regime-specific risk-adjusted returns.

