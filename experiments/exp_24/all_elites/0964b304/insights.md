# Factor `0964b304` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b965ddc5`; explore=`8bf6a7c6`; inspirations=`202d22cd`, `3368fac7`

## Why this mutation
The parent program suffers from excessive turnover and sensitivity to intraday noise. By replacing the 90-bar DECAYLINEAR with a longer 252-bar window and integrating a volume-based liquidity penalty, we stabilize signal churn and volatility sensitivity while diversifying the momentum mechanism.

## Insights used
- turnover_optimization
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Increased signal smoothing window to 252 bars and added a liquidity-based dampener.** — Extending the smoothing window reduces rank autocorrelation and turnover costs, while multiplying the signal by volume-relative liquidity helps filter out price moves driven by transient gaps rather than fundamental information.
2. **Replaced rolling mean of range volatility with EMA(20) for range-based scaling.** — EMA provides a smoother response to volatility changes than a simple rolling mean, reducing signal jitter during regime shifts and improving the stability of the long-only book ranking.

