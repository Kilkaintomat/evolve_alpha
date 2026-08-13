# Factor `30e629cb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19fc8e7b`; explore=`5dc1c0dc`; inspirations=`0d26eac4`, `9ec0c09e`

## Why this mutation
I am introducing an overnight-vs-intraday gap-reversal mechanism to complement the existing residual reversal signal, addressing the stagnation in alpha signal generation. By shortening the reversal horizon and applying a dynamic macro-filter, I aim to improve the signal-to-noise ratio in the beta-neutral book while maintaining structural stability.

## Insights used
- mechanism_expansion
- strategy_mutation
- turnover_optimization

## Concrete changes from the parent
1. **Integrated an overnight gap return component as a microstructure anomaly indicator, calculated as (open/previous_close - 1).** — Overnight gaps often incorporate overnight news-flow that is mean-reverting at the intraday level; adding this provides a distinct source of alpha from the existing VWAP pressure and residual reversal mechanisms, increasing cross-sectional signal diversity.
2. **Reduced the reversal horizon from 21 days to 10 days and applied a shorter (60-day) DECAYLINEAR to increase signal responsiveness.** — Signal turnover was too high for a 120-day decay, yet responsiveness was lagging. A 10-day reversal captured in a 60-day decay window balances faster alpha capture with manageable turnover costs.

