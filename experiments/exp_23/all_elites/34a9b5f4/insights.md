# Factor `34a9b5f4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f211336`; explore=`1b7b9636`; inspirations=`197ef987`, `ed23959a`

## Why this mutation
I am introducing a smoother, non-binary liquidity gate and a more robust volatility-dampening mechanism to address the high-turnover and poor consistency issues identified in the lineage. By replacing the sharp binary Amihud gate with a sigmoid and refining the regime-adjustment, I expect to improve signal persistence and reduce the turnover-related fitness drag.

## Insights used
- turnover_optimization
- liquidity_gate
- regime_damping

## Concrete changes from the parent
1. **Replaced binary sigmoids in liquidity and regime gating with softer, 4.0-coefficient logistic functions.** — Binary gates create excessive churn during transition regimes; softening these filters allows the strategy to maintain exposure more consistently, reducing turnover while keeping the beneficial filtering property.
2. **Replaced clip-based regime gating with a soft-thresholding approach.** — Clipped signals often zero out valid alpha in low-volatility regimes; a soft-threshold approach ensures that even during calm periods, the signal remains active, improving market coverage and signal utility.
3. **Increased the final EMA smoothing window from 12 to 20 bars.** — The current excessive turnover (83.6 annual) significantly penalizes fitness; increasing the smoothing window improves signal inertia and lowers transaction costs without sacrificing the core alpha logic.

