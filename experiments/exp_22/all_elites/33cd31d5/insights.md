# Factor `33cd31d5` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`4d17db06`; explore=`ba949d19`; inspirations=`f96c32e8`, `5883c1be`

## Why this mutation
The program suffers from high turnover (signal_turnover_ann=66.0) and poor consistency (martin_recency=-4.071). I am refining the signal construction to favor structural persistence by increasing the decay window and introducing a more robust, regime-aware volatility denominator, mitigating the turnover costs that currently penalize the fitness.

## Insights used
- [turnover_optimization][harmful][high]
- [signal_stagnation][fragile][high]
- [microstructure_mechanics][beneficial][medium]

## Concrete changes from the parent
1. **Increased DECAYLINEAR smoothing window and incorporated a more stable volatility normalization.** — Increasing the DECAYLINEAR window from 15 to 30 bars directly reduces signal churn, lowering the turnover regularizer. Using a 252-day volatility denominator instead of a 60-day window provides a more stable regime normalization.
2. **Added multiplicative interaction between overnight gap and relative volume.** — Weighting the gap signal by relative volume (rank-normalized) filters out low-conviction overnight noise, focusing capital on high-participation events which historically show better persistence.

