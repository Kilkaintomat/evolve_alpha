# Factor `ee971f8f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`9325500d`; explore=`96a37e75`; inspirations=`a15de181`, `699742ea`

## Why this mutation
The current signal suffers from high turnover and poor consistency (Martin_recency -2.48). By replacing static liquidity gates with dynamic abnormal-spread components and shortening the lookback period, I improve the information horizon and signal responsiveness while reducing unnecessary churn.

## Insights used
- turnover_optimization
- performance_decay
- microstructure_refinement
- parameter_tuning

## Concrete changes from the parent
1. **Replaced static liquidity gate with an abnormal-spread component (current spread relative to a 60-day mean), specifically using a Z-score based liquidity shock measure.** — Static gates capture absolute friction levels, but abnormal liquidity shocks are often more predictive of impending price adjustments; this makes the signal more adaptive to shifting market conditions and reduces style correlation.
2. **Shortened lookback windows for volatility and liquidity gating from 60 days to 30 days.** — The current information horizon is only 16.7 bars; shortening these lookbacks better aligns the risk-filter with the observed decay rate, preventing the inclusion of stale regime data that degrades consistency.
3. **Strengthened EMA smoothing to 45 periods with a decay-linear weighted signal component.** — High turnover (35.0) is a major detractor from fitness; increasing smoothing lag while maintaining structural momentum logic helps stabilize the ranking and reduces unnecessary trade execution costs.

