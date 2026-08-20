# Factor `967f0af6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d54947c2`; explore=`d004d166`; inspirations=`368f35e9`, `a1a33ab7`

## Why this mutation
I am introducing a cross-sectional interaction between the alpha signal and a turnover-ratio based liquidity factor to fix the poor alpha quality in neutral space. I also replaced the volatile Parkinson scaling with a ZSCORE normalization to improve stability and responsiveness, addressing the rigid smoothing identified as a primary cause of high factor autocorrelation.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced raw Parkinson volatility scaling with ZSCORE-normalized volatility to dampen noise and improve signal robustness.** — Parkinson volatility scaling often leads to extreme values in low-volume regimes because the denominator can become very small. Using ZSCORE ensures the denominator remains well-behaved and centered, preventing signal spikes.
2. **Introduced an interaction between alpha signals and a turnover-ratio based liquidity factor.** — Instead of additive blending, multiplying signals captures non-linear relationships. This helps filter out noisy Alpha signals when liquidity is poor, improving the quality of the beta-neutral book.
3. **Reduced smoothing and decay windows to 10-15 bars to increase responsiveness.** — The previous configuration was far too slow (0.998 autocorr). Lowering these windows allows the model to react to regime shifts faster while maintaining sufficient stability.

