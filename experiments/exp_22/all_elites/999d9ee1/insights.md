# Factor `999d9ee1` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`95155c67`; explore=`6af477ee`; inspirations=`407b1085`, `70c33364`

## Why this mutation
The parent program shows high turnover and inconsistent performance (martin_recency -0.39). By increasing smoothing of the residual trend component and softening the signal tail amplification with a lower exponent, I expect to improve turnover-adjusted fitness and reduce drawdown.

## Insights used
- [turnover_reduction][beneficial][high]
- [parameter_tuning][fragile][medium]
- [turnover_regularization][beneficial][high]

## Concrete changes from the parent
1. **Increased smoothing of the residual trend signal by lengthening the decay window from 63 to 126.** — Longer-horizon trend signals are more persistent and less prone to high-frequency noise, which reduces portfolio turnover and improves the turnover-adjusted fitness metric.
2. **Reduced the SIGNEDPOWER exponent from 2.0 to 1.4.** — An exponent of 2.0 was overly aggressive, amplifying noise and leading to higher drawdown; a softer exponent of 1.4 provides a better balance between signal tail conviction and noise suppression.

