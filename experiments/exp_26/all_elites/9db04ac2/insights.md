# Factor `9db04ac2` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`4b820bda`; explore=`3b428307`; inspirations=`ea584780`, `844a0f97`

## Why this mutation
The current factor suffers from high turnover and style crowding, negatively impacting the turnover-regularized fitness. I am increasing the smoothing window and introducing a trend-volatility quality metric to differentiate the mechanism and improve consistency (martin_recency) while reducing unnecessary churn.

## Insights used
- turnover_optimization
- strategy_mutation
- risk_mitigation

## Concrete changes from the parent
1. **Increased the final smoothing window from EMA(30) to EMA(60) to reduce signal churn; also switched to a persistent EMA-based volatility target for risk gating.** — High turnover regularization currently suppresses net fitness. Increasing the smoothing window forces the strategy to prioritize longer-term alpha persistence, while dynamic volatility targets help reduce MDD during regime shifts, addressing both turnover and risk consistency.
2. **Introduced a trend quality gate using the ratio of trend to volatility (signal-to-noise ratio).** — By filtering for higher signal-to-noise trends, we reduce the influence of 'noise-heavy' price action that causes high-turnover signals, directly tackling the style correlation and turnover issues identified in recent lineage.

