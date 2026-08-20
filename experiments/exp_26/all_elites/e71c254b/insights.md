# Factor `e71c254b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b110c6fa`; explore=`7cc5d109`; inspirations=`1ed12cfa`, `ea8b93df`

## Why this mutation
The signal is currently too slow and overly sensitive to extreme tails via SIGNEDPOWER. By replacing the 20-day Parkinson volatility dampener with a 5-day window for faster regime detection and softening the signal exponent, we aim to stabilize returns and reduce drawdown, aligning with the identified needs for better risk-adjusted performance.

## Insights used
- [strategy_mutation][beneficial][medium]
- [parameter_optimization][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Shortened the Parkinson volatility dampener window from 20 to 5 bars.** — Allows the signal to react faster to sudden spikes in market stress, improving risk-adjusted returns during regime shifts.
2. **Reduced the SIGNEDPOWER exponent from 2.0 to 1.5.** — Softens the impact of extreme cross-sectional outliers, reducing tail sensitivity that can lead to excessive drawdown and poor risk-adjusted metrics.

