# Factor `543b961d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`49183919`; explore=`4d17db06`; inspirations=`bb5947ca`, `c1e1f625`

## Why this mutation
I am introducing a multi-scale volatility normalization to replace the static EMA window and increasing the signal persistence via a longer decay window to combat the high turnover observed in the lineage. By combining these structural changes, the factor should achieve better risk-adjusted consistency while maintaining the responsiveness gained from the microstructure (gap/intraday) components.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[fragile][high]
- parameter_tuning[rigid][medium]

## Concrete changes from the parent
1. **Replaced the static 21-day EMA volatility dampener with a dual-time-frame Parkinson volatility ratio (21-day EMA / 252-day EMA).** — Static volatility windows often fail during regime shifts; using a relative ratio of short-to-long term volatility scales the signal by current idiosyncratic risk intensity, which improves robustness and helps capture regime-based anomalies.
2. **Increased the final signal smoothing window from 8 to 25 days using DECAYLINEAR.** — The previous smoothing (8 days) was too short, driving high turnover and regularizer costs. Extending this to 25 days reinforces signal persistence, reduces transaction churn, and improves the beta-neutral book stability.

