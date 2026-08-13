# Factor `7bfd1dd3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57a45479`; explore=`6d4d93e4`; inspirations=`19fc8e7b`, `309389b7`

## Why this mutation
I am addressing excessive signal turnover and poor tail-risk adjustment identified in the insights by replacing the static 60-bar DECAYLINEAR with a more adaptive 20-bar EMA and introducing a volatility-scaling mechanism. These changes should improve information decay and stabilize the risk-adjusted returns (Martin ratio) while maintaining the structural integrity of the multi-factor composite.

## Insights used
- [turnover_optimization][harmful][high]
- [risk_management][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Reduced temporal smoothing window from 60-bar DECAYLINEAR to 20-bar EMA.** — High autocorrelation and excessive turnover were limiting the factor's information decay. A shorter, adaptive smoothing window improves responsiveness to recent market information while reducing signal stickiness.
2. **Implemented volatility-based alpha scaling by dividing the composite signal by the recent 20-bar Parkinson volatility.** — Scaling by volatility addresses the inconsistent Martin ratio by penalizing alpha in high-dispersion, high-risk regimes, which should lead to more stable book performance.

