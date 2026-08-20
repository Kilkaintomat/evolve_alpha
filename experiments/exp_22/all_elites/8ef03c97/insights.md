# Factor `8ef03c97` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4cb576fd`; explore=`3ddcf550`; inspirations=`4823b4ba`, `8b7ac96e`

## Why this mutation
I am addressing the high turnover and inconsistency identified in the lineage by replacing the short 5-bar smoothing with a 30-bar window and integrating a macro-tilt using USDRUB to capture systematic regime shifts. This combination targets the fragility in Martin_recency while optimizing for persistence and reducing transaction costs.

## Insights used
- strategy_mutation: High signal turnover (128.4) penalizes fitness significantly. Current decay of 5 bars is too low for a noisy microstructure signal.
- policy_bias_optimization: The signal lacks a macro-tilt. Incorporate USDRUB or BRENT returns as a conditioning factor to capture systematic risk exposure differences between names.
- strategy_mutation: Factor autocorrelation (0.698) is too low for optimal turnover. Increase DECAYLINEAR window from 5 to 20 to improve signal persistence and reduce transaction costs.

## Concrete changes from the parent
1. **Increased signal smoothing window from 5 to 30 bars using WMA_CN.** — Short decay windows (5 days) exacerbate turnover costs and result in low rank autocorrelation; increasing to 30 days improves persistence and reduces transaction regularizer impact.
2. **Integrated a 60-day USDRUB price-change trend as a macro conditioning scalar.** — Existing signals were purely microstructure-based and volatile; adding a macro-tilt aligns the strategy with broader systematic currency cycles, which helps stabilize returns across time blocks.

