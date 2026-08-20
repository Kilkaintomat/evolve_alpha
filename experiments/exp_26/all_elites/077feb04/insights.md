# Factor `077feb04` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a15de181`; explore=`96a37e75`; inspirations=`9325500d`, `2496d20e`

## Why this mutation
Acting on the harmful turnover insights, I extended the smoothing EMA to 90 days to drastically reduce churn. I incorporated a Corwin-Schultz spread trend component—measuring the deviation from the 60-day mean—to turn static liquidity gates into dynamic microstructure shock filters, improving signal consistency and addressing the Martin_recency degradation.

## Insights used
- [turnover_optimization]
- [performance_decay]
- [microstructure_refinement]

## Concrete changes from the parent
1. **Extended the final signal smoothing EMA window from 25 to 90 days.** — High signal turnover (35.0) significantly eats into fitness via the turnover regularizer. Increasing the smoothing window forces the signal to capture persistent regime-level trends rather than daily microstructure noise, which aligns better with the long-only/beta-neutral book constraints.
2. **Replaced the static liquidity gate with an abnormal spread component (spread / TS_MEAN(spread, 60)).** — Static gates only penalize consistently illiquid assets. By measuring the deviation of current spreads from their rolling mean, we can identify and fade liquidity shocks, which serves as a more predictive signal for short-term microstructure friction.

