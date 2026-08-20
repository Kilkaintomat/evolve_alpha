# Factor `aeaa4529` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`8890559a`; explore=`49bf367d`; inspirations=`d32b8de0`, `803d3fd0`

## Why this mutation
The signal turnover of 159.6 is excessive; I am replacing the volatile rank-based liquidity filter and short-window momentum with longer-decay components (252 days) to stabilize rankings. Additionally, I am replacing the rigid clipping/ZSCORE logic with a tanh transformation to suppress outliers while preserving rank information more gracefully than simple truncation.

## Insights used
- High turnover (159.6) significantly penalizes fitness.
- The signal clipping at [-3, 3] and ZSCORE normalization are rigid.
- The signal turnover of 159.6 indicates signal noise. Mutation should increase smoothing periods (e.g., DECAYLINEAR to 252).

## Concrete changes from the parent
1. **Increased decay duration for momentum and liquidity components from 120/30-day windows to 252-day windows.** — Longer decay windows dampen the intra-day and intra-week sensitivity to transient noise, which is expected to lower the high annual signal turnover (159.6) and improve the RankIC information ratio.
2. **Replaced rigid clipping and ZSCORE with a tanh-based squashing function for signal normalization.** — Tanh provides a smooth, non-linear mapping that keeps extreme signals within a $[-1, 1]$ range while preserving the relative ranking order better than binary clipping, which can discard information about the magnitude of large outliers.

