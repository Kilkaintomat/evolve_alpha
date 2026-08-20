# Factor `f2c5f967` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19095e48`; explore=`5066b6ee`; inspirations=`776b9f9d`, `93e50340`

## Why this mutation
The signal suffer from excessive turnover and negative recency metrics, indicating the alpha is either too noisy or poorly timed. By replacing the static VWAP pressure with a more robust, non-linear interaction and extending smoothing, we aim to improve risk-adjusted consistency (Martin ratio) while keeping the signal responsive enough to capture information diffusion.

## Insights used
- turnover_reduction
- mechanism_diversification
- performance_gap

## Concrete changes from the parent
1. **Implemented non-linear scaling for microstructure pressure using SIGNEDPOWER to dampen outlier influence.** — Linear pressure metrics often overreact to extreme intraday deviations; non-linear scaling preserves the directionality of the signal while reducing the impact of volatile noise, which contributes to lower turnover and better consistency.
2. **Increased EMA smoothing span from 40 to 60 days and introduced rank-based normalization for the composite factor.** — Deepening the smoothing addresses the high turnover penalty observed in the current lineage, while rank-normalization ensures the factor remains robust against cross-sectional outliers in the beta-neutral book construction.

