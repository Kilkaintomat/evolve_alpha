# Factor `7c0e802e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`081dcb19`; explore=`2a91a6ad`; inspirations=`55bc28fd`, `4cac9530`

## Why this mutation
Increased signal decay and introduced a dynamic liquidity-based microstructure filter to reduce turnover and enhance signal persistence. These changes address the high-turnover penalty while scaling the signal for improved regime consistency.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR window from 60 to 252 bars for the primary trend momentum signal.** — Extending the decay period reduces signal churn (and turnover regularizer penalty) by prioritizing persistent, long-term trends over transient daily fluctuations, which aligns with the need to improve signal_turnover_ann metrics.
2. **Added a 60-day turnover ratio dynamic multiplier to the microstructure reversion component.** — Scaling the mean-reversion component by a liquidity proxy (turnover ratio) ensures that the reversion signal is only active during regimes where microstructure shocks are likely to be mean-reverting rather than indicative of structural breakdowns, increasing signal quality.

