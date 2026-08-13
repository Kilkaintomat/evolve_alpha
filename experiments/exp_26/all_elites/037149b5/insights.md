# Factor `037149b5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4cac9530`; explore=`cb10eec8`; inspirations=`1cd8c57a`, `ac6c17a5`

## Why this mutation
The signal is improved by introducing a cross-sectional ZSCORE for Parkinson volatility, normalizing risk across names more effectively than the current rank-based gate. I also replaced the cascaded 60-day decay filters with a single 120-day WMA_CN to reduce lag and improve the decay-to-turnover trade-off, aiming to stabilize the Martin ratio.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced Parkinson Volatility rank-based scaling with ZSCORE normalization and moved from cascaded DECAYLINEAR filters to a single WMA_CN filter.** — ZSCORE normalization provides a more granular risk-adjustment across the cross-section compared to the rank-based gate, which discards magnitude information. Replacing cascaded decay windows with a single weighted moving average reduces cumulative lag, aiming to improve return consistency and the Martin ratio.

