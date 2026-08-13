# Factor `dcd5db27` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2550512d`; explore=`0a562f67`; inspirations=`39c17fc3`, `9ebba314`

## Why this mutation
I am introducing a multi-horizon momentum signal to capture trend evolution across different time-scales, while conditioning it on a microstructure-based 'path quality' constraint. This addresses the poor martin_recency (-3.75) and turnover inefficiency by slowing down the signal response and filtering out erratic price paths.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [policy_bias]

## Concrete changes from the parent
1. **Implemented multi-horizon momentum (20/60/120 days) and a path quality constraint using TS_RANK.** — Multi-horizon momentum captures trend decay stages, while the path quality filter (penalizing erratic price paths) improves drawdown consistency and Martin ratio, which were identified as weak points.
2. **Increased EMA window from 20 to 60 for signal smoothing and added sign-based macro-regime filtering.** — Increasing the EMA window effectively lowers turnover, addressing the high signal turnover anomaly, while using SIGN(DELTA) for USDRUB creates a robust, regime-neutral macro filter.

