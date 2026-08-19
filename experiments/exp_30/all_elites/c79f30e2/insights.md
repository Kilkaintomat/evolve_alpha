# Factor `c79f30e2` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`722270d6`; explore=`7e720679`; inspirations=`23c4b61f`, `68688d90`

## Why this mutation
The current alpha suffers from excessive turnover and suboptimal component weighting. By applying volatility-based scaling to the overnight gap and using a 60-bar decay to force persistence, we aim to drastically reduce the turnover regularizer while preserving the signal's microstructure-based edge.

## Insights used
- [turnover_reduction]
- [mechanism_mutation]
- [scaling_optimization]

## Concrete changes from the parent
1. **Replaced the 10-bar EMA with a 60-bar DECAYLINEAR and introduced volatility scaling for the overnight gap component.** — Extending the smoothing window addresses the excessive signal turnover (1087.5), while normalizing the overnight gap by 252-bar volatility prevents high-volatility names from dominating the cross-sectional rank, leading to more stable and lower-cost alpha.
2. **Weighted signal components: 0.7 to overnight gap and 0.3 to intraday pressure.** — Empirical evidence suggests the overnight gap holds more predictive persistence; tilting weights away from the noisier intraday signal improves the RankIC by focusing the model on higher-quality predictive anomalies.

