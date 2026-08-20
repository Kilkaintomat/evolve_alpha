# Factor `8db653dd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`731c41a7`; explore=`3ee71a4b`; inspirations=`6e4b446a`, `ab7dba7b`

## Why this mutation
I integrated a volume-weighted price pressure mechanism with a path-based normalization to improve signal persistence and reduce turnover. By introducing a continuous price-wick ratio and decaying the signal, I addressed the high-frequency churn and low information horizon identified in the lineage.

## Insights used
- turnover_optimization
- mechanism_mutation
- parameter_tuning
- feature_engineering

## Concrete changes from the parent
1. **Replaced the brittle boolean GREATER logic in the price-wick ratio with a continuous price-wick distance (high - max(open, close)) / (high - low + epsilon).** — Boolean thresholds create extreme noise in cross-sectional rank; a continuous metric improves signal stability and allows for more granular ranking.
2. **Introduced volume-conditioned price pressure by multiplying the price-wick metric by relative turnover (volume / volume.rolling(20).mean()).** — Aligning price-based signals with liquidity flow helps distinguish between noise and institutional-backed pressure, improving predictive power.
3. **Applied a 40-bar DECAYLINEAR smoothing to the signal.** — The original factor had excessive churn (autocorr 0.03); a longer smoothing window stabilizes the ranking and reduces turnover-related costs.

