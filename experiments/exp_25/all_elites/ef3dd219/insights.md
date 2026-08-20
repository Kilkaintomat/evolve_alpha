# Factor `ef3dd219` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62aaa64c`; explore=`da4f5e5e`; inspirations=`28608178`, `82ac6847`

## Why this mutation
This model integrates the structural price-volume correlation strengths of the high-fitness parent with the stylistic diversity of microstructure-based signals. By replacing boolean logic with continuous ZSCORE-based rank differences and introducing a macro-regime filter, we stabilize signal turnover and improve responsiveness to market regimes.

## Insights used
- High factor_autocorr_raw (0.989) and signal_turnover_ann (25.7) suggest the factor is too slow, causing excessive turnover regularization. Introduce a faster mean-reverting term to improve responsiveness.
- Performance is currently dominated by slow momentum-like signals. Integrate a microstructure-based anomaly like the Amihud illiquidity or Corwin-Schultz spread to increase stylistic diversity and lower style_max_corr.
- Introduce a macro-conditioned tilt by multiplying the signal by the signed trend of USDRUB or Brent. This exploits regime-dependent behavior not currently captured by cross-sectional price-volume patterns.

## Concrete changes from the parent
1. **Replaced boolean signal logic with continuous ZSCORE-based difference to reduce discretization noise and improve rank stability.** — Boolean signals often create 'flipping' behavior at boundaries, leading to high turnover; continuous signals allow for smoother transitions and better performance capture.
2. **Integrated an Amihud illiquidity proxy and a macro-trend filter (USDRUB) as multipliers to the base signal.** — Adding idiosyncratic microstructure and macro-regime conditioning reduces style correlation with naive momentum factors and allows the factor to adapt to changing market environments.
3. **Increased smoothing window length using DECAYLINEAR to target lower rank turnover.** — Aligning the decay duration with the 126-bar block assessment stabilizes the signal and reduces the annual turnover regularizer penalty.

