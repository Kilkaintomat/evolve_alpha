# Factor `2d518fd8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8890559a`; explore=`49bf367d`; inspirations=`d32b8de0`, `803d3fd0`

## Why this mutation
The factor suffers from high turnover and noise; I replaced the rigid clipping and ZSCORE with a smooth non-linear tanh squashing function to preserve information while limiting outliers, and extended the decay periods for trend and liquidity filters to stabilize the signal and reduce turnover. These changes leverage the beneficial insights regarding turnover optimization and threshold tuning to improve the rank_ic and signal consistency.

## Insights used
- High turnover (159.6) significantly penalizes fitness. Autocorrelation 0.62 indicates signal noise. Mutation should increase smoothing periods (e.g., DECAYLINEAR to 252) or introduce a rank-neutralizing persistence filter to lower turnover.
- The signal clipping at [-3, 3] and ZSCORE normalization are rigid. The low rank_ic (0.0295) suggests the signal is noisy. Replace strict clipping with a non-linear squashing function like tanh to preserve ranking information.

## Concrete changes from the parent
1. **Replaced rigid interval clipping with a non-linear tanh squashing function for signal normalization.** — Strict clipping ([-3, 3]) discards information about the magnitude of outliers; tanh squashes the signal into a continuous range while preserving relative ordering, which reduces noise and improves rank_ic.
2. **Increased the smoothing decay periods for trend and liquidity components (from 120/30 to 252/90).** — Longer decay periods reduce sensitivity to daily transient noise, lowering signal turnover costs and stabilizing the cross-sectional ranking.

