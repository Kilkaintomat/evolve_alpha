# Factor `8f13f2d4` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`49bf367d`; explore=`43c3d133`; inspirations=`d32b8de0`, `c710e37a`

## Why this mutation
I am combining the most robust components of the parent strategies (residual momentum and VWAP divergence) while introducing a regime-switching coefficient for trend persistence to address the poor Martin_recency. By replacing static coefficients with a volatility-weighted decay and employing a tanh-based squashing function, we stabilize the signal against turnover spikes while preserving structural information.

## Insights used
- High turnover (159.6) significantly penalizes fitness. Autocorrelation 0.62 indicates signal noise. Mutation should increase smoothing periods (e.g., DECAYLINEAR to 252) or introduce a rank-neutralizing persistence filter to lower turnover.
- The signal clipping at [-3, 3] and ZSCORE normalization are rigid. The low rank_ic (0.0295) suggests the signal is noisy. Replace strict clipping with a non-linear squashing function like tanh to preserve ranking information.
- Negative martin_recency (-4.01) indicates inconsistent performance across time blocks. Replace static decay linear weights with a regime-switching coefficient based on recent market volatility levels to adapt to varying market regimes.

## Concrete changes from the parent
1. **Replaced static signal clipping with a tanh-based squashing function.** — Tanh provides a smooth, non-linear mapping that keeps the signal bounded without the brittle artifacts caused by hard truncation, helping maintain better RankIC consistency.
2. **Implemented a regime-switching coefficient for the momentum component based on 60-day rolling return volatility.** — Adapting signal intensity to market volatility regimes directly addresses the poor performance consistency (Martin_recency) by dampening the alpha when market conditions become too erratic for trend-following.

