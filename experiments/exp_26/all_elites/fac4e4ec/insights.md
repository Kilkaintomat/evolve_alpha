# Factor `fac4e4ec` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f2a17b6`; explore=`16ac3d06`; inspirations=`f2c5f967`, `085dacba`

## Why this mutation
The current factor suffers from high turnover and inconsistent recent performance (negative martin_recency). By introducing a volatility-scaling term to normalize the gap signal and adopting a DECAYLINEAR smoothing window for the microstructure proxy, I aim to dampen noise-driven churn while keeping the novel Corwin-Schultz mechanism.

## Insights used
- strategy_mutation
- policy_bias
- strategy_mutation

## Concrete changes from the parent
1. **Introduced volatility scaling to the gap signal by dividing by TS_STD, and transitioned microstructure proxy smoothing from simple mean to DECAYLINEAR.** — Scaling by volatility prevents high-volatility regimes from overwhelming the signal, while DECAYLINEAR provides more responsive yet stable smoothing than a simple arithmetic mean, addressing the negative martin_recency.
2. **Extended EMA lookback for the gap signal and applied cross-sectional ZSCORE before weighting.** — Increasing the EMA window directly targets the high turnover_reg penalty observed in lineage metrics, while ZSCORE normalization ensures that the gap component remains comparable across the cross-section.

