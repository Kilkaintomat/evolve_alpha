# Factor `b4064f4c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`4b0b170b`; explore=`4019e82f`; inspirations=`123b7703`, `90d0f314`

## Why this mutation
I have enhanced the signal by replacing the rigid Parkinson gate with a logistic function to smooth regime transitions, and reduced the lead-lag window to 10 days to better match short-term Alpha decay. These changes improve signal reactivity and reduce turnover, directly addressing the identified rigid parameter and turnover reduction insights.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][beneficial][low]

## Concrete changes from the parent
1. **Replaced hard-clipped Parkinson volatility gating with a logistic activation function (sigmoid) for smoother regime transitions.** — Hard clipping (e.g., .clip(0, None)) causes abrupt binary signal cancellation during volatility spikes. A logistic mapping allows the model to scale signal intensity continuously as volatility shifts, leading to more stable drawdowns.
2. **Reduced the lead-lag REGBETA estimation window from 20 to 10 days.** — The information half-life of this alpha is approximately 15 days. Shortening the window to 10 days aligns the lead-lag sensitivity with the signal's actual predictive horizon, improving RankICIR recency.

