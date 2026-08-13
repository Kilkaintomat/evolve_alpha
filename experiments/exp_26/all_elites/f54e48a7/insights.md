# Factor `f54e48a7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d72c9034`; explore=`5b023ca6`; inspirations=`856b7297`, `8dbbbebb`

## Why this mutation
I integrated a more sophisticated Amihud-style illiquidity measure to capture microstructure frictions and replaced the fast EMA(10) with a slower DECAYLINEAR(40) to stabilize the signal and reduce turnover costs. Additionally, I extracted the overnight gap as a distinct component to balance its high-frequency signal against the slower momentum features.

## Insights used
- [turnover_reduction] [harmful] [high]
- [mechanism_innovation] [beneficial] [high]
- [strategy_mutation] [beneficial] [medium]

## Concrete changes from the parent
1. **Replaced high-churn EMA(10) smoothing with a slower DECAYLINEAR(40) to reduce signal turnover and improve persistence.** — High turnover (23.1) was penalized by the turnover regularizer. DECAYLINEAR provides a more robust, linearly fading memory that forces signal stability over a longer horizon.
2. **Integrated Amihud illiquidity (median residual return / value) as a core factor component.** — This captures microstructure frictions that are currently underexploited, adding a distinct mechanism to reduce overlap with standard momentum/reversal styles.
3. **Isolated the overnight gap return as an independent component within the composite factor.** — By separating the high-frequency overnight signal from the slower momentum factors, the model can better calibrate their weights, leading to more stable composite rankings.

