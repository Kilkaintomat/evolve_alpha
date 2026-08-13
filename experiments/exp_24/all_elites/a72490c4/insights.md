# Factor `a72490c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7cf9b01d`; explore=`f447400e`; inspirations=`f0519a21`, `4582ead2`

## Why this mutation
The current factor suffers from high style correlation and excessive smoothing-induced decay of microstructure sensitivity. By replacing the global vol_dampener with dynamic rank-based scaling and aligning signal windows to 21 days, we aim to improve responsiveness and reduce style-crowding while maintaining cross-sectional consistency.

## Insights used
- strategy_mutation [harmful] [high]: Factor uses heavy EMA(60) smoothing, leading to extremely high autocorrelation (0.996). While stable, this obscures fast microstructure signals. Reduce EMA window to increase responsiveness to market regime shifts.
- style_diversification [fragile] [high]: The signal has a high style_max_corr (0.880), indicating it is a near-clone of existing momentum/volatility factors. Introduce a macro-conditioned tilt (e.g., USDRUB sensitivity) to decouple from existing library assets.
- mechanism_tuning [beneficial] [medium]: The vol_dampener (p_vol/p_vol_moving_avg) is applied globally as a divisor. This creates massive cross-sectional outliers. Replace the division with a neutral clipping or rank-based scaling to maintain cross-sectional consistency.

## Concrete changes from the parent
1. **Reduced signal smoothing window and replaced global volatility division with cross-sectional rank-based scaling.** — High raw autocorrelation (0.996) indicates the signal is too sluggish; reducing the EMA window increases sensitivity. Replacing global division with RANK() avoids cross-sectional outliers that destabilize the beta-neutral book.
2. **Added a USDRUB-trend macro-tilt and aligned all internal windows to a 21-day cycle.** — Integrating macro-trends like USDRUB decoheres the factor from pure momentum, helping to lower style-max-corr. Aligning windows ensures all microstructure components respond to the same market regime period.

