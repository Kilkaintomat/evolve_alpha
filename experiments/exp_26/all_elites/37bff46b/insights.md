# Factor `37bff46b` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`92e952aa`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `98ea55f3`

## Why this mutation
The mutation addresses the high turnover bottleneck identified in the parent by implementing stronger signal persistence via longer EMA windows and structural dampening. By replacing fragile, high-churn microstructure estimates with a robust combination of volume-weighted trends and regime-aware scaling, we aim to improve net fitness while preserving the observed rank IC gains.

## Insights used
- strategy_mutation
- threshold_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Increased signal smoothing from short-term EMA to 120-day EMA and added a log-volume conviction filter.** — High turnover (261.1) was eroding net fitness; increasing the smoothing window reduces high-frequency churn, while logarithmic volume scaling prevents extreme volume outliers from distorting the cross-sectional rank.
2. **Replaced the volatile Corwin-Schultz spread estimator with a 252-day EMA-smoothed version.** — The original estimator was too noisy, creating unstable factor signals; long-term smoothing stabilizes the microstructure friction proxy, leading to more consistent performance across regimes.

