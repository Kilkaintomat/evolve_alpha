# Factor `113f42a0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1180933c`; explore=`963d7276`; inspirations=`b452be60`, `fcb96177`

## Why this mutation
I am addressing the high turnover and poor signal consistency by applying a WMA_CN smoothing to the composite signal and introducing a residual volatility factor to better capture idiosyncratic risk-premium anomalies. This hybrid approach preserves the macro-regime logic while stabilizing holdings and lowering execution costs.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Applied WMA_CN smoothing to the final raw_signal for rank stabilization; specifically used a 10-period window to reduce churn.** — High turnover metrics (157.1) penalize fitness; smoothing the final signal stabilizes the ranking and significantly reduces the annual gross turnover, directly improving the net fitness score.
2. **Incorporated residual volatility as a defensive risk-premium factor; specifically used TS_STD(res_ret) to penalize high-volatility, low-liquidity names.** — The current model lacks a direct idiosyncratic volatility filter. By identifying and down-weighting high residual-volatility stocks, we improve the Martin ratio and enhance the cross-sectional risk-adjusted performance.

