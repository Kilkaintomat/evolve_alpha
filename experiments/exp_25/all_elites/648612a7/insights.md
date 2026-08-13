# Factor `648612a7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3a2d0cf8`; explore=`f7855849`; inspirations=`deddb5cc`, `79e71138`

## Why this mutation
This factor integrates volume-based microstructure friction with long-term trend consistency to address excessive churn and signal decay. By conditioning price momentum with relative turnover and normalizing via volatility, we create a more robust and persistent signal that bridges the gap between fast microstructure signals and slow trend-following.

## Insights used
- Current IMAX60 factor is highly persistent (autocorr 0.944), causing high turnover-related cost regularizer (0.085 subtracted). Reduce persistent signal bias by introducing faster-moving components or mean-reversion logic.
- IMAX60 captures trend recency but ignores price-volume interplay. Integrate volume data (e.g., turnover/value) to condition the high-water mark, creating a volume-weighted peak factor to improve selection_pnl.
- Positive RankIC (0.0158) but negative fitness suggest excessive churn or poor tail-risk management. Introduce volatility scaling (e.g., TS_STD) to dampen signals when market-residual returns are unstable.

## Concrete changes from the parent
1. **Introduced a volume-conditioned trend signal that combines price-level recency with relative turnover.** — By scaling the peak-recency by relative volume, we prioritize trends supported by conviction (liquidity), which helps filter out noise-driven price spikes and improves selection quality.
2. **Added dynamic volatility normalization using rolling standard deviation of returns.** — Normalizing the signal by trailing realized volatility suppresses erratic signals during high-variance regimes, effectively managing tail-risk and improving the risk-adjusted performance (Martin ratio).

