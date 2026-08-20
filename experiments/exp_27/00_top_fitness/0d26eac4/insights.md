# Factor `0d26eac4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775f0ce7`; explore=`7d0676b5`; inspirations=`1ff34a7a`, `d94b7d8d`

## Why this mutation
The mutation addresses the high turnover and low decay horizon by significantly lengthening the DECAYLINEAR smoothing window to 90 bars, consistent with successful high-fitness inspirations. It also incorporates a more robust abnormal volume measure and a Parkinson-based volatility scaling to stabilize the signal against microstructure shocks.

## Insights used
- strategy_mutation
- turnover_regularization
- anomaly_mechanism

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 20 to 90 bars and introduced a Parkinson-based volatility scaler.** — Extending the decay window stabilizes signal turnover and improves the information decay horizon, which directly addresses the high turnover noted in the lineage while mimicking successful architectures.
2. **Replaced the simple gap reversal with a composite signal blending overnight gap, abnormal volume, and flow-proxy correlations.** — Combining multiple microstructure signals into a single composite rank reduces reliance on a single, noisy anomaly, improving the overall RankICIR and beta-neutral book performance.

