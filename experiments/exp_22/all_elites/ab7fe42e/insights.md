# Factor `ab7fe42e` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7803a162`; explore=`e0fff426`; inspirations=`0ce3c517`, `e80729ee`

## Why this mutation
Increased signal smoothing and normalized volatility to align with the observed short information decay horizon. By dampening churn and enhancing the microstructure friction component, we reduce the turnover regularizer and increase persistent alpha capture.

## Insights used
- [turnover_optimization][beneficial][high]
- [volatility_scaling][fragile][low]

## Concrete changes from the parent
1. **Increased signal smoothing via DECAYLINEAR from 15d to 45d to stabilize ranking.** — High autocorrelation (0.92) combined with excessive turnover (59.9) penalized fitness; longer smoothing reduces churn and improves long-term signal persistence.
2. **Shortened volatility normalization window from 20d to 5d.** — Matching the volatility normalization window to the 5d ic_decay_horizon improves responsiveness to regime shifts in microstructure friction.

