# Factor `552df7db` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`6c934ec5`; explore=`f33cc73f`; inspirations=`1870ab1e`, `451aef62`

## Why this mutation
I am refining the ensemble by increasing the window length of the momentum component to 180 days to reduce turnover and align with the beneficial strategy_mutation insight. Additionally, I am replacing the noisy Parkinson volatility dampener with a more stable, cross-sectional turnover-weighted volatility filter to improve the signal's consistency and Martin ratio.

## Insights used
- High turnover (111.4) penalizes fitness; the current ensemble is too sensitive to short-term fluctuations. Increase EMA/window lengths in the components to stabilize rankings and reduce turnover.
- The 'vol_dampener' (Parkinson range ratio) adds noise instead of quality. Replace this non-linear scaling with a simpler cross-sectional volatility filter or inverse-variance weighting.

## Concrete changes from the parent
1. **Increased the momentum window from 126 to 180 days and added a cross-sectional volatility dampener.** — Expanding the momentum window improves signal stability and reduces turnover, directly addressing the high turnover penalty. Replacing the volatile Parkinson-based dampener with a cross-sectional volatility filter (inverse TS_STD) provides a more robust mechanism for controlling signal exposure.

