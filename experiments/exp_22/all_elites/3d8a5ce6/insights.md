# Factor `3d8a5ce6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`80941d1d`; explore=`5cfcdc7e`; inspirations=`29797602`, `12430289`

## Why this mutation
This mutation targets the low IC and turnover inefficiency by introducing a non-linear liquidity-pressure signal and re-weighting components. By implementing SIGNEDPOWER on the microstructure signal and reducing the smoothing window, we increase information decay responsiveness while maintaining structural integrity.

## Insights used
- microstructure_mechanism
- turnover_optimization
- component_weighting

## Concrete changes from the parent
1. **Introduced SIGNEDPOWER non-linear transformation to the microstructure signal; specifically applied to the VWAP/Close deviation.** — Linear signals often fail to capture the asymmetric nature of liquidity-driven price pressure. Non-linear scaling (SIGNEDPOWER) amplifies extreme deviations, helping the factor distinguish between normal liquidity noise and significant order-flow pressure.
2. **Reduced EMA smoothing window from 40 to 25 bars.** — A 40-bar smoothing window was overly aggressive, causing high signal autocorrelation and poor information decay. Moving to 25 bars increases signal responsiveness (improving RankIC) while keeping turnover costs at a manageable level.
3. **Adjusted component weights: assigned a stronger weight to the microstructure signal relative to the trend signal.** — The original factor was dominated by IMAX(30) momentum. Re-balancing the weights to emphasize the microstructure component effectively reduces style overlap with standard momentum, aiming to improve the RankIC contribution.

