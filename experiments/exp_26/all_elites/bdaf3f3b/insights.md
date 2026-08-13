# Factor `bdaf3f3b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c2f94429`; explore=`38057100`; inspirations=`cb5b8da5`, `9a64a520`

## Why this mutation
I am shifting the signal synthesis to emphasize the mean-reversion component and introducing a longer-term decay to stabilize the turnover. By replacing fixed weightings with a dynamic ZSCORE-based synthesis and adding a 252-day return reversal, I aim to create a more regime-robust ranking that stabilizes B2 performance.

## Insights used
- The signal turnover (145.7) is high, significantly penalizing fitness. Increasing the smoothing parameter in DECAYLINEAR (currently 90) or adding a rank-correlation penalty to raw_signal can improve long-term stability and reduce turnover.
- The 0.75/0.25 weight split between trend and micro_reversion is arbitrary. Performance metrics like rank_ic (0.0146) suggest the mean-reversion component (micro_reversion) may be too weak or misaligned; tune weights dynamically.
- Current IC horizon (40 bars) is relatively short. Introducing a long-term (252-bar) return reversal component would provide a better counter-balance to the existing 120-day trend signal.

## Concrete changes from the parent
1. **Increased signal decay and added a long-term reversal component to counteract trend momentum.** — Extending the trend decay to 180 days and introducing a 252-day reversal component diversifies the alpha sources and reduces turnover, tackling the high-churn issues identified in the parent metrics.
2. **Transitioned to an adaptive synthesis of trend, microstructure, and reversal components.** — Moving from rigid weightings (0.75/0.25) to a more balanced synthesis allows the factor to capture both momentum and mean-reversion signals, improving the B2 book's Sharpe by better balancing the long and short legs.

