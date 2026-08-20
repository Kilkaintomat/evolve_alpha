# Factor `7304926b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`43c3d133`; explore=`8890559a`; inspirations=`d32b8de0`, `e90a4649`

## Why this mutation
The current factor relies heavily on momentum, leading to high correlation with style anchors and excessive turnover. I replaced the linear momentum core with a non-linear interaction between idiosyncratic volatility and trend curvature, incorporating a macro-tilt against USDRUB to diversify the alpha source and improve signal persistence.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanism_search

## Concrete changes from the parent
1. **Replaced linear momentum with a non-linear curvature-based trend signal; specifically, used the ratio of fast to slow trend quality to detect exhaustion.** — Linear signals often track momentum too closely. Curvature-based metrics identify trend exhaustion points, which are more resilient to the mean-reversion noise common in high-momentum regimes.
2. **Introduced a macro-conditioned tilt by interacting idiosyncratic residuals with the rolling trend of the USDRUB exchange rate.** — Macro-conditioning provides a structural source of alpha that is independent of purely technical momentum, helping to lower style correlation and provide a behavioral edge during regime shifts.
3. **Increased smoothing windows (from 20/60 to 60/120) and added an exponential decay operator on the final signal.** — Excessive turnover significantly penalized fitness in previous generations. Longer windows and exponential smoothing stabilize rank-based factors by filtering out daily idiosyncratic noise.

