# Factor `b5d32696` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d4c0ba1`; explore=`ed9ef467`; inspirations=`495e4c36`, `9dad45b2`

## Why this mutation
I am shifting from a multi-component blend to a focused hierarchy of robust signals by replacing the over-parameterized signal synthesis with a cleaner, rank-based liquidity-gated trend. By replacing the high-autocorrelation 20d EMA with a shorter 10d EMA and applying a non-linear SIGNEDPOWER transformation to liquidity shocks, I expect to reduce signal turnover without compromising information decay, addressing the documented turnover and recency ICIR failures.

## Insights used
- turnover_regularization
- strategy_mutation
- structure_simplification

## Concrete changes from the parent
1. **Implemented non-linear transformation of liquidity shocks using SIGNEDPOWER to better capture non-linear microstructure dynamics.** — Liquidity risk is often convex; linear ZSCORing suppresses the informative tail of liquidity shocks. This transformation improves responsiveness to idiosyncratic liquidity events.
2. **Simplified signal synthesis hierarchy and reduced EMA smoothing window from 20 to 10 days.** — The previous 20d EMA introduced excessive lag, causing recency ICIR decay. Shortening to 10d balances the IC decay horizon while maintaining turnover constraints.

