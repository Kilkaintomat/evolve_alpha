# Factor `014342e3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`36b9ddf0`; explore=`884e6dec`; inspirations=`c6de47e0`, `44c94f0c`

## Why this mutation
I am stabilizing the overly-noisy Corwin-Schultz signal by replacing the aggressive raw turnover with a multi-scale (5d/20d) spread blend and introducing a macro-regime filter using USDRUB trends to damp signal noise. The sign inversion requested is implemented, and the signal response is dampened to reduce churn and improve rank_icir.

## Insights used
- Factor displays very high signal turnover (63.8) compared to the raw autocorrelation (0.908), suggesting the rank transformation is too sensitive to short-term noise.
- The Corwin-Schultz spread proxy uses a 15-day window; consider a multi-scale approach by blending a shorter (5d) and longer (20d) window to stabilize the liquidity friction signal.
- The RankIC (-0.0020) is near zero, indicating the current combination of spread and gap is not capturing consistent directional alpha. Flip the sign of the raw_signal.
- Introduce a macro-conditioning term by multiplying the signal by the sign of the recent (20d) trend of USDRUB; macro-regime filtering often enhances residual-book stability in the MOEX universe.

## Concrete changes from the parent
1. **Implemented multi-scale Corwin-Schultz spread estimation by blending 5-day and 20-day horizons.** — Provides a more robust microstructure friction signal less prone to high-frequency noise outbursts, improving signal stability.
2. **Added macro-regime conditioning by multiplying signal with the sign of 20-day USDRUB price trends.** — Helps filter out signal noise during periods of high currency volatility, improving the signal-to-noise ratio in residual alpha generation.
3. **Flipped the sign of the raw_signal and reduced EMA smoothing window.** — Corrects the sign-inversion issue observed in historical RankIC and speeds up signal responsiveness to align with observed IC decay horizons.

