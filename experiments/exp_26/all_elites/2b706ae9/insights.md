# Factor `2b706ae9` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`77157663`; explore=`08802d2a`; inspirations=`64f9e0b9`, `3448973b`

## Why this mutation
The current factor suffers from excessive signal turnover (214.0) and unstable recent performance (Martin recency -2.68). By applying DECAYLINEAR to the final signal, I increase signal persistence and decay high-frequency noise, which will lower turnover costs and improve recency-weighted metrics.

## Insights used
- turnover_optimization
- performance_recency

## Concrete changes from the parent
1. **Implemented DECAYLINEAR smoothing on the final integrated signal.** — This smooths the factor over a 60-day window to reduce rapid portfolio churn and improve signal persistence, directly addressing the high annual turnover penalty (turnover_reg) seen in the current version.
2. **Introduced a recency-weighted decay on the trend component.** — By using a shorter-span EMA (20d) within the trend calculation, the factor becomes more responsive to recent information, which should improve the martin_recency metric that currently penalizes the model for inconsistency.

