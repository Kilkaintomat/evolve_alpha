# Factor `89b22f40` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`62aaa64c`; explore=`28608178`; inspirations=`06873bb1`, `68156a7f`

## Why this mutation
The current factor suffers from high style correlation and slow adaptation. By incorporating liquidity-weighted microstructure spreads and a macro-trend interaction, we move away from saturated momentum styles and improve the factor's sensitivity to structural regime shifts.

## Insights used
- High factor_autocorr_raw (0.989) and signal_turnover_ann (25.7) suggest the factor is too slow, causing excessive turnover regularization. Introduce a faster mean-reverting term to improve responsiveness.
- Performance is currently dominated by slow momentum-like signals. Integrate a microstructure-based anomaly like the Amihud illiquidity or Corwin-Schultz spread to increase stylistic diversity and lower style_max_corr.
- Introduce a macro-conditioned tilt by multiplying the signal by the signed trend of USDRUB or Brent. This exploits regime-dependent behavior not currently captured by cross-sectional price-volume patterns.

## Concrete changes from the parent
1. **Integrated Amihud-style liquidity-adjusted microstructure reversal.** — Replacing naive volume-price correlations with liquidity-scaled price pressure (Amihud variant) targets microstructure frictions directly, reducing style correlation with momentum.
2. **Added a macro-regime interaction term using Brent oil trend directionality.** — Multiplicative interaction with Brent trends allows the factor to flip signals based on external commodity macro regimes, enhancing adaptability to market-wide shifts.
3. **Reduced smoothing window from 60 to 20 bars using DECAYLINEAR.** — Accelerated smoothing allows the signal to react faster to alpha decay, reducing the turnover penalty by better aligning signal persistence with market dynamics.

