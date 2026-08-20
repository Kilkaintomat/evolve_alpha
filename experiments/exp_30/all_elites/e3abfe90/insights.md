# Factor `e3abfe90` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b9e1567e`; explore=`66bb3c14`; inspirations=`84457208`, `a2c789b9`

## Why this mutation
The factor currently suffers from excessive turnover and rank autocorrelation, leading to a high turnover regularizer. I will introduce a 60-bar EMA smoothing mechanism to replace the high-churn 20-bar window and incorporate a volatility-adjusted liquidity filter using the Parkinson range to improve cross-sectional quality.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover (610.1) is excessive, leading to a high turnover regularizer (1.525) that drags fitness below zero. The 20-bar DECAYLINEAR smoothing is insufficient to stabilize the signal.
- [mechanism_design][beneficial][medium]: Overnight gaps often reflect volatility clusters. Incorporate an interaction with the trailing 252-bar volatility or a Parkinson range to filter out low-conviction gaps.
- [parameter_tuning][fragile][medium]: The 20-bar standard deviation for normalizing gaps is too short, capturing transient noise. Increasing the window to 60-120 bars should reduce signal volatility and improve RankIC consistency.

## Concrete changes from the parent
1. **Increased the gap normalization window from 20 to 60 bars and replaced DECAYLINEAR(20) with EMA(60).** — Extending the normalization and smoothing windows reduces sensitivity to transient noise and stabilizes the rank ordering, which is essential to lowering the annual turnover and the associated regularizer penalty.
2. **Added a Parkinson volatility filter to the overnight gap signal.** — Using the 20-bar high/low range (Parkinson volatility) to scale the gap signal filters out low-volatility, noisy gaps, focusing the alpha on regimes with clearer price discovery.

