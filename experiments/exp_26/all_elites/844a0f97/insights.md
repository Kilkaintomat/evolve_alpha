# Factor `844a0f97` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`699742ea`; explore=`81f787c9`; inspirations=`96a37e75`, `a7a14fcd`

## Why this mutation
I am introducing a volatility-regime-switching mechanism to stabilize the factor during high-volatility episodes, addressing the poor martin_recency score. I am also replacing the static volatility dampener with a term-structure-based volatility measure to better capture microstructure friction, leveraging the beneficial insight regarding Parkinson range term structure.

## Insights used
- [strategy_mutation][beneficial][high]
- [performance_analysis][fragile][high]
- [microstructure_adjustment][beneficial][medium]

## Concrete changes from the parent
1. **Introduced a regime-switching gate based on the ratio of short-term vs long-term Parkinson volatility.** — High martin_recency suggests the signal is unstable during volatility spikes. By scaling the entire signal by the inverse of the ratio of 5d to 60d volatility, we effectively 'de-risk' the portfolio when short-term volatility deviates significantly from the long-term trend.
2. **Replaced the simple Parkinson vol_dampener with a term-structure-aware liquidity-risk adjustment.** — The previous dampener was overly rigid and lagged too much. By using the difference between short-term Parkinson range and its 60-day moving average, we capture 'abnormal' volatility, which is a better proxy for microstructure friction.

