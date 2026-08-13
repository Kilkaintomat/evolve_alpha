# Factor `709fb29e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ca8c4f17`; explore=`6e8c30be`; inspirations=`5c6554cc`, `cb562678`

## Why this mutation
To address the high turnover regularizer, I am replacing the reactive 5-day mean-reversion with a decay-based smoothing mechanism and introducing a price-volume correlation to detect institutional flows. This structural change aims to improve signal persistence and Martin ratio while reducing the turnover penalty by prioritizing institutional-backed movements over noise.

## Insights used
- [turnover_optimization]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced reactive TS_MEAN-based microstructure signal with a DECAYLINEAR-smoothed Price-to-VWAP divergence.** — High turnover (48.2) was driven by reactive signals; decay-based smoothing adds persistence and reduces daily churn, directly addressing the turnover penalty.
2. **Added a volume-price correlation component using CORR(volume, ret, 20) to detect institutional conviction.** — Detecting institutional flow helps filter high-conviction trends from volume spikes, improving the quality of the signal and reducing sensitivity to noise-based turnover.

