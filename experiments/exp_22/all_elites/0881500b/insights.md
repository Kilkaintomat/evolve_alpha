# Factor `0881500b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`37ddcecd`; explore=`3826fa10`; inspirations=`c9c913b3`, `427ad1e7`

## Why this mutation
Combining aggressive turnover reduction to fix the high signal churn with a multi-scale momentum and volume-based mechanism to improve signal quality. This approach addresses the negative martin_recency observed in recent progeny while preserving the beta-residual skill identification.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [performance_bottleneck]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 5 to 60 bars.** — High factor turnover (81.7) significantly penalizes fitness; lengthening the decay window stabilizes the ranking, improves autocorrelation, and reduces the turnover regularizer.
2. **Added a long-term (252-day) momentum component to the composite factor.** — Anchoring the short-term residual momentum with a long-term trend component provides stability, which helps mitigate the poor recency-adjusted performance (negative martin_recency).
3. **Integrated a volume-price trend (VPT) proxy using volume-weighted price changes.** — Diversifies the factor away from pure price-based momentum, reducing style_max_corr and capturing institutional flow conviction that standard momentum misses.

