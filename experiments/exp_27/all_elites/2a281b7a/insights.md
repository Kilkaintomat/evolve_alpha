# Factor `2a281b7a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`089f970b`; explore=`3377434e`; inspirations=`d0a9e8fa`, `406b48cc`

## Why this mutation
I am combining the structural robustness of gap-drift decomposition with a simplified liquidity-adjusted flow mechanism to address the turnover penalty and signal-to-noise issues observed in recent candidates. By simplifying the interaction term and replacing the overly complex Amihud/Brent gating with a direct liquidity-volume ratio, the factor maintains its structural edge while reducing noise amplification.

## Insights used
- turnover_optimization
- liquidity_bias
- strategy_mutation

## Concrete changes from the parent
1. **Simplified the composite interaction term by removing complex macro (Brent) and liquidity (Amihud) gates in favor of a direct liquidity-volume ratio.** — The previous complex interaction terms led to noise amplification and poor Rank IC. A direct volume-to-value ratio is a more robust proxy for institutional conviction and liquidity-adjusted momentum, leading to higher stability in the cross-sectional signals.
2. **Reduced EMA smoothing window from 180 to 90 bars.** — The 180-bar window was overly stale, causing the signal to lose predictive power (decay horizon). A 90-bar EMA provides a better trade-off between responsiveness to market shifts and maintaining low signal turnover to satisfy the regularizer.

