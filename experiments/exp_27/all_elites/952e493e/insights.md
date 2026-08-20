# Factor `952e493e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1af89488`; explore=`50e069ab`; inspirations=`fb9f2fb9`, `3a0fe2a0`

## Why this mutation
The current factor suffers from high turnover and sluggishness due to a 30-day DECAYLINEAR window and stable correlation metrics. I am reinventing the signal by decomposing it into faster overnight (gap) and intraday (volume-divergence) components, and shortening the smoothing window to improve responsiveness and reduce turnover drag.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [volatility_normalization][fragile][medium]

## Concrete changes from the parent
1. **Implemented overnight-intraday decomposition to capture distinct sentiment shifts.** — Separating the overnight gap from intraday returns allows the factor to distinguish between fundamental open-market sentiment and intra-day microstructure flow, improving ICIR by targeting information arrival habits.
2. **Shortened the signal smoothing window from 30 to 10 days.** — The previous 30-day window was too sluggish for the current turnover regime. Reducing it to 10 days increases signal responsiveness and lowers signal turnover costs, directly addressing the high autocorrelation observed.
3. **Introduced high-frequency Parkinson volatility (5-day) to scale the signal.** — Replacing 20-day volatility with a 5-day estimate better captures current intraday regime changes, preventing stagnant signals from being over- or under-weighted during volatile periods.

