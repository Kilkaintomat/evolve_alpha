# Factor `8cfa70b0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cff97a67`; explore=`1a312405`; inspirations=`f7a1ba87`, `90b6f0ab`

## Why this mutation
The current implementation suffers from excessive turnover and high correlation with standard styles due to simple additive combinations. By integrating a non-linear interaction between Amihud-style liquidity pressure and normalized volume, and significantly increasing the smoothing window to dampen churn, we target the harmful turnover metrics while diversifying the signal mechanism.

## Insights used
- Turnover is excessive (45.1) relative to the 10x target for slow signals. Reduce turnover by increasing the DECAYLINEAR window or adding stronger rank-autocorrelation constraints to improve the fitness.
- The fusion uses simple ZSCORE summation. Replace with a non-linear interaction or a rank-based combination to capture non-linear alpha signals.
- Add a macro-conditioned component (e.g., USDRUB correlation) to the alpha, as current components focus solely on micro-structure, limiting style diversification.

## Concrete changes from the parent
1. **Replaced linear summation of Z-scores with a multiplicative interaction between liquidity pressure and abnormal volume; specifically, calculated (price_pressure * abnormal_volume).** — Linear combinations often wash out conditional microstructure effects; multiplicative interactions explicitly target regimes where high pressure coincides with liquidity shocks, transferring better to future models by capturing non-linear alpha capture.
2. **Increased the EMA smoothing window from 25 to 90 bars; also added a 60-bar rolling correlation with USDRUB as a macro-tilt.** — Expanding the smoothing window directly addresses the problematic turnover regularizer penalty, while adding the USDRUB correlation improves style diversification, reducing the style_max_corr toward the target.

