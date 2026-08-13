# Factor `97bc74f0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b88f83eb`; explore=`2bee9ca4`; inspirations=`ef50d377`, `ccdaa1c7`

## Why this mutation
I integrated an overnight gap component to capture structural alpha less sensitive to intraday liquidity noise, as suggested by the performance gap and mechanism exploration insights. Simultaneously, I increased the signal smoothing (DECAYLINEAR) of the macro-conditioned momentum to reduce the high signal turnover identified as a harmful bottleneck.

## Insights used
- turnover_reduction
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Introduced an daily overnight gap component (Open/Close) and a ZSCORE-based normalization for the component signals.** — Replacing noisy intraday residual returns with overnight gaps filters out microstructure liquidity noise, while ZSCORE ensures cross-sectional consistency across different signal types, helping stabilize the ranking.
2. **Increased signal smoothing horizon for macro-conditioned momentum from 120 to 252 days.** — High signal turnover was identified as a primary performance penalty; increasing the decay window significantly smooths the output, reducing churn and improving the RankICIR/fitness.

