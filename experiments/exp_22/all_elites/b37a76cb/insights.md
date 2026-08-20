# Factor `b37a76cb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`add72ed2`; explore=`626f90d2`; inspirations=`2d829e38`, `2e7d0e0a`

## Why this mutation
I am introducing an Amihud-inspired illiquidity measure to differentiate the mechanism from pure momentum and address the negative Martin ratio by filtering for stability. The EMA window is increased to reduce turnover as identified in the insights, and the gap signal is boosted to improve market-tail exploitation.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [policy_bias]

## Concrete changes from the parent
1. **Increased EMA window for smoothing to 10 bars and introduced an Amihud-style illiquidity proxy (turnover / abs(ret)).** — Increasing the smoothing window reduces high signal churn (high turnover costs), while the illiquidity proxy adds structural information distinct from pure price action, helping differentiate the factor's strategy.
2. **Re-weighted components to prioritize the conditional gap signal.** — Increasing the influence of the regime-conditioned gap (gap * TS_CORR(gap, mkt, 20)) allows the model to better exploit the market-tail behavior that is a known source of alpha in this liquid universe.

