# Factor `de4e5f4a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`769bd7b3`; explore=`c0574e5b`; inspirations=`82579af3`, `f409f5c4`

## Why this mutation
This model abandons unstable cumulative price logic in favor of a robust cross-sectional volume-price interaction mechanism. By using the cross-sectional rank of volume-weighted relative price deviation and neutralizing for market beta, we address the turnover and stability issues identified in both parents while targeting a persistent microstructure anomaly.

## Insights used
- strategy_mutation
- turnover_reduction
- mechanism_shift

## Concrete changes from the parent
1. **Replaced cumulative price logic with a cross-sectional volume-weighted price anomaly.** — Cumulative returns are highly path-dependent and noisy; replacing them with a standardized, volume-weighted relative price deviation improves cross-sectional stability and captures market pressure more effectively.
2. **Added beta-neutralization to the price series calculation.** — The B2 metrics of the parents were poor, indicating market exposure contamination; explicitly subtracting the rolling beta-residual return ensures the ranking targets stock-specific skill.

