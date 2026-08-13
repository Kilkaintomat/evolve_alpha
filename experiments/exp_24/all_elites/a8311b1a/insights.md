# Factor `a8311b1a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5ab777b`; explore=`f6b662a2`; inspirations=`e40fdb86`, `8a90f8b8`

## Why this mutation
This model synthesizes the volume-shift mechanism of Parent 1 with the volatility-normalization logic suggested by the insights. By replacing simple volume differences with a volatility-weighted, price-interaction signal and applying decay-based smoothing, we expect to reduce signal noise and improve the consistency of returns across market regimes.

## Insights used
- mechanism_expansion][beneficial][high]
- parameter_tuning][fragile][medium]
- mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Integrated price-volume interaction and volatility normalization into the core signal; replaced raw volume delta with (close/vwap - 1) weighted by the inverse of the Parkinson range (high/low).** — This change captures liquidity shocks more effectively by accounting for intraday price pressure (close vs vwap) while scaling by volatility ensures that the signal does not over-react to noise periods, which should stabilize the ranking.
2. **Replaced the simple TS_SUM with a DECAYLINEAR smoothing mechanism over a 126-bar window.** — Extending the window to 126 bars reduces high-frequency churn, and applying decay-based weighting prioritizes recent information, balancing the need for low signal turnover with responsiveness to new regime information.

