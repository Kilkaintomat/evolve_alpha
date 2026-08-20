# Factor `1dc11264` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0cdffd80`; explore=`26662550`; inspirations=`d6dca84c`, `2ab1da82`

## Why this mutation
The mutation shifts from high-turnover short-term signals to a more persistent microstructure model by incorporating DECAYLINEAR smoothing and expanding the correlation window. By switching to relative volume (turnover ratio) and augmenting the intraday return with overnight gaps, we aim to better isolate structural liquidity frictions while reducing signal noise.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_regularization][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Replaced high-frequency 6-day window with a 15-day window and added DECAYLINEAR smoothing.** — Increasing the window and adding smoothing reduces turnover-induced performance drag and helps capture more persistent microstructure patterns, improving the signal-to-noise ratio.
2. **Migrated from log-volume changes to turnover ratio normalization.** — Relative volume (turnover) provides a more stable liquidity proxy than absolute log-changes, reducing the impact of scale-related noise and improving cross-sectional consistency.

