# Factor `864e5b8a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc20d929`; explore=`95613b3f`; inspirations=`3c92e39f`, `73ecfa1e`

## Why this mutation
I integrated a sign-flipping microstructure mean-reversion component into the existing trend-following model to capture overnight gap anomalies, addressing the lack of reversal logic. By Z-scoring individual components before aggregation and applying a multi-window ensemble, I reduced volatility and improved signal robustness.

## Insights used
- strategy_mutation
- signal_stabilization
- parameter_tuning

## Concrete changes from the parent
1. **Integrated overnight gap reversal logic with a volatility-scaled sign-flip mechanism.** — Overnight gaps often overreact to news, creating mean-reversion opportunities; by flipping the signal sign when the gap exceeds 60-day volatility, we capture this anomaly.
2. **Standardized components using ZSCORE before multiplication.** — Multiplying raw ratios can lead to volatility dominance; Z-scoring ensures each component contributes equally to the factor, stabilizing the cross-sectional ranking.
3. **Implemented a multi-window ensemble (20, 60-day lookbacks) for trend and conviction signals.** — Ensembling reduces reliance on a single regime window, allowing the factor to adapt to different market cycles and reducing signal noise.

