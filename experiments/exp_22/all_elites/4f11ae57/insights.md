# Factor `4f11ae57` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38f312ec`; explore=`8d805f9d`; inspirations=`cd03cd5d`, `f6708fe3`

## Why this mutation
I am replacing the unstable macro-multiplier with a more robust structural Amihud liquidity component and extending the momentum window to improve signal persistence. These changes address the turnover and instability issues identified in the lineage while preserving the core beta-neutral momentum mechanism.

## Insights used
- turnover_regularization
- mechanism_design
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the volatile USDRUB binary macro-trend multiplier with a persistent Amihud liquidity divergence factor.** — The previous macro-tilt was binary and noisy; replacing it with Amihud (ret.abs() / value) identifies price impact per unit of volume, which is a structural feature of market liquidity that tends to be more consistent than macro regime shifts.
2. **Increased the momentum lookback window from 60 to 126 bars and integrated a volatility dampener using 126-day Parkinson range.** — Longer windows reduce noise and rank sensitivity, promoting stability in the long-only book, which directly addresses the high turnover regularizer penalizing fitness.

