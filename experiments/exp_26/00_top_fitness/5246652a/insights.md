# Factor `5246652a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b3408238`; explore=`f325dd65`; inspirations=`3f84371b`, `efa2d807`

## Why this mutation
The current factor suffers from high turnover and signal noise. I am introducing a liquidity-beta factor (Amihud-based) to diversify away from redundant momentum and implementing a more adaptive volatility-term structure filter to improve recency-weighted consistency.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][harmful][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Incorporated an Amihud-based liquidity-beta shock feature.** — This captures sensitivity to market-wide funding shocks, diversifying the signal away from standard momentum and reversal patterns which are currently saturated.
2. **Replaced the 60-day Parkinson filter with a more responsive 20-day volatility-term structure gate.** — Matching the volatility filter to shorter, more relevant time windows improves the stability of the ranking during recent regime shifts, directly addressing the poor martin_recency.
3. **Increased the DECAYLINEAR aggregation window from 20 to 60 days.** — This reduces signal churn and increases the information horizon, addressing the low ic_decay_horizon_raw and excessive signal turnover.

