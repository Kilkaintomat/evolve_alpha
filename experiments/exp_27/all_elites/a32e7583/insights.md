# Factor `a32e7583` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0a9e8fa`; explore=`5dc1c0dc`; inspirations=`0d26eac4`, `ab09741c`

## Why this mutation
Increased signal efficiency by introducing an overnight gap mean-reversion term and replacing the rigid 21-day reversal with a faster 10-day window to capture short-term liquidity exhaustion. These refinements target the high signal turnover and poor Martin ratio consistency identified in the parent programs while maintaining the robust residual-based alpha structure.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Integrated an overnight gap mean-reversion term into the alpha composite; specifically added (o/c.shift(1)-1) as a contrarian signal.** — Overnight gaps in MOEX often contain mean-reversion potential; incorporating this term provides a distinct microstructure signal from the existing residual and VWAP pressure components, improving signal-to-noise ratio.
2. **Replaced the 21-day reversal horizon with a 10-day window and reduced the DECAYLINEAR smoothing window to 90 bars.** — The 21-day window was too slow to capture rapid liquidity exhaustion, while the 120-bar decay induced excessive churn. Bridging these parameters improves responsiveness and aligns turnover with regularizer efficiency.

