# Factor `2eeeb8b3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`41b2adb7`; explore=`8216f0c1`; inspirations=`99f1e5af`, `2046a81c`

## Why this mutation
I am shifting the focus from price-momentum to microstructure-based alpha by tempering high-turnover components and introducing a lead-lag mechanism informed by liquidity shocks. This should reduce the regularizer penalty while improving signal persistence and style independence.

## Insights used
- turnover_reduction
- mechanism_overspecification
- strategy_mutation

## Concrete changes from the parent
1. **Increased signal smoothing window and applied non-linear decay to the liquidity factor.** — Extending the smoothing window from 126 to 252 bars reduces high-frequency signal churn and the associated regularizer penalty, aligning with the target of lower signal turnover.
2. **Introduced a lead-lag mechanism using lagged volume-weighted returns.** — Replacing static momentum with a cross-sectional lead-lag signal leverages information diffusion delay, which is a structural inefficiency that is more robust than simple price-momentum.

