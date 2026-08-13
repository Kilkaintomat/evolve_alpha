# Factor `cd606ac9` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`1701fb9a`; explore=`d6cf3de8`; inspirations=`0820604b`, `24f29880`

## Why this mutation
The current factor suffers from high turnover and poor signal stability (high factor_autocorr_raw). By increasing the final smoothing window and adopting a non-linear vol-of-vol gate, we improve the RankICIR and reduce unnecessary signal churn.

## Insights used
- High factor_autocorr_raw (0.959) and annual turnover (53.9) indicate excessive signal churn. Mutation should prioritize increasing the EMA window in the final step to improve turnover and stability.
- The negative martin_recency (-4.025) suggests poor consistency across time blocks. Introduce a regime-switching mechanism using RUONIA or USDRUB trends to modulate the factor strength during volatile market phases.

## Concrete changes from the parent
1. **Increased final smoothing EMA window from 12 to 20.** — Extending the smoothing window reduces the high frequency noise that drives signal churn without sacrificing the core momentum signal, directly addressing the high turnover and low RankICIR observed in lineage data.
2. **Added a USDRUB-trend regime modulator to the signal.** — Integrating the trend of the USDRUB exchange rate as a multiplier helps stabilize performance across different macro regimes, aiming to improve the negative martin_recency by dampening the signal during unfavorable macro environments.

