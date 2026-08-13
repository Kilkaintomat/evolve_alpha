# Factor `14ac57e6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b965ddc5`; explore=`7e70e36d`; inspirations=`9058fe78`, `24d3a300`

## Why this mutation
The signal is improved by introducing an Amihud illiquidity penalty to reduce noise in illiquid regimes and by replacing the binary seasonality filter with a continuous cyclical time-encoding. This combination improves signal quality while maintaining structural coherence with the current low-churn, high-fitness strategy.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][beneficial][high]
- [anomaly_mechanism][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a 60-day Amihud-based illiquidity penalization mechanism.** — Amihud measures price impact per unit of volume; incorporating a trailing 60-day average helps filter out transient liquidity gaps that create noise, helping the signal focus on information-driven returns.
2. **Replaced binary day-of-month indicators with a continuous cyclical encoding.** — Cyclical encoding (sin/cos of the day-of-month) provides a smoother gradient for the ranker compared to binary masks, reducing abrupt daily jumps in the signal and improving stability.

