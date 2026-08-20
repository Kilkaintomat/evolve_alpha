# Factor `d491f6d2` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`73a66489`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `98a6f4be`

## Why this mutation
The signal turnover was identified as a persistent drag on fitness. By increasing the smoothing window to 90 bars and incorporating a seasonal dividend component, the strategy gains higher-quality, lower-churn signals while maintaining the proven beta-neutral momentum core.

## Insights used
- strategy_mutation
- turnover_tuning
- threshold_tuning

## Concrete changes from the parent
1. **Increased EMA smoothing window from 60 to 90 bars.** — Extending the smoothing window directly addresses the turnover regularizer penalty, reducing signal inertia and allowing for more stable cross-sectional ranks, which improves the net fitness score.
2. **Replaced simple dividend mean with a 252-bar seasonal dividend sum.** — Dividend payouts are inherently seasonal; replacing the simple 60-bar mean with a 252-bar window captures the annual payout cycle, creating a more robust and persistent fundamental anchor for the momentum alpha.

